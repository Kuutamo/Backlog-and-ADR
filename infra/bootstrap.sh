#!/usr/bin/env bash
# GCP-projektin kertaluonteinen alustus (D-03, ADR-012).
#
# Luo sen, mitä OpenTofu ja GitHub Actions tarvitsevat ennen kuin ne voivat itse hallita
# ympäristöä: rajapinnat, OpenTofun tilabucketin, Workload Identity Federationin GitHubille
# ja julkaisun palvelutilin. Avaimia ei luoda.
#
# Aja Cloud Shellissä projektin omistajana:
#   PROJECT_ID=oma-projekti bash infra/bootstrap.sh
#
# Skriptin voi ajaa uudelleen: olemassa olevia resursseja ei luoda uudestaan.
set -euo pipefail

: "${PROJECT_ID:?Anna projektin tunniste: PROJECT_ID=oma-projekti bash infra/bootstrap.sh}"
REGION="${REGION:-europe-north1}"
# GitHub-repon numeerinen tunniste (gh api repos/Kuutamo/Backlog-and-ADR --jq .id). Sitä käytetään
# nimen sijaan, koska se ei siirry toiselle repolle, vaikka nimi vapautuisi.
GITHUB_REPOSITORY_ID="${GITHUB_REPOSITORY_ID:-1467698334}"

POOL="github"
PROVIDER="github-actions"
SA_NAME="deployer"
SA_EMAIL="${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"
STATE_BUCKET="gs://${PROJECT_ID}-tofu-state"

g() { gcloud "$@" --project="$PROJECT_ID" --quiet; }
exists() { gcloud "$@" --project="$PROJECT_ID" --quiet >/dev/null 2>&1; }

echo "==> Projekti ${PROJECT_ID}, alue ${REGION}"
PROJECT_NUMBER="$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)')"

echo "==> Otetaan rajapinnat käyttöön"
g services enable \
  run.googleapis.com \
  sqladmin.googleapis.com \
  iap.googleapis.com \
  artifactregistry.googleapis.com \
  secretmanager.googleapis.com \
  iam.googleapis.com \
  iamcredentials.googleapis.com \
  sts.googleapis.com \
  compute.googleapis.com \
  servicenetworking.googleapis.com \
  cloudresourcemanager.googleapis.com \
  monitoring.googleapis.com \
  logging.googleapis.com

echo "==> OpenTofun tilabucket ${STATE_BUCKET}"
if ! exists storage buckets describe "$STATE_BUCKET"; then
  g storage buckets create "$STATE_BUCKET" \
    --location="$REGION" \
    --uniform-bucket-level-access \
    --public-access-prevention
fi
# Versiointi: vahingossa rikottu tilatiedosto voidaan palauttaa edellisestä versiosta.
g storage buckets update "$STATE_BUCKET" --versioning

echo "==> Julkaisun palvelutili ${SA_EMAIL}"
if ! exists iam service-accounts describe "$SA_EMAIL"; then
  g iam service-accounts create "$SA_NAME" \
    --display-name="GitHub Actions: OpenTofu ja julkaisu"
fi
# Testiprojektin laajat oikeudet: OpenTofu luo verkon, tietokannan, palvelut ja niiden
# IAM-sidokset. Kiristetään, kun resurssit vakiintuvat (ADR-012).
for role in \
  roles/editor \
  roles/resourcemanager.projectIamAdmin \
  roles/iam.serviceAccountAdmin \
  roles/run.admin \
  roles/iap.admin \
  roles/secretmanager.admin \
  roles/servicenetworking.networksAdmin; do
  g projects add-iam-policy-binding "$PROJECT_ID" \
    --member="serviceAccount:${SA_EMAIL}" \
    --role="$role" \
    --condition=None >/dev/null
done
g storage buckets add-iam-policy-binding "$STATE_BUCKET" \
  --member="serviceAccount:${SA_EMAIL}" \
  --role=roles/storage.objectAdmin >/dev/null

# Tunnuksen saa vain päähaarasta ajettu työnkulku, joka käyttää ympäristöä test. Pelkkä repon
# tunniste päästäisi läpi minkä tahansa haaran työnkulun ilman PR:ää ja CI:tä.
echo "==> Workload Identity Federation GitHub Actionsille"
if ! exists iam workload-identity-pools describe "$POOL" --location=global; then
  g iam workload-identity-pools create "$POOL" \
    --location=global \
    --display-name="GitHub"
fi
if ! exists iam workload-identity-pools providers describe "$PROVIDER" \
  --location=global --workload-identity-pool="$POOL"; then
  g iam workload-identity-pools providers create-oidc "$PROVIDER" \
    --location=global \
    --workload-identity-pool="$POOL" \
    --display-name="GitHub Actions" \
    --issuer-uri="https://token.actions.githubusercontent.com" \
    --attribute-mapping="google.subject=assertion.sub,attribute.repository=assertion.repository,attribute.repository_id=assertion.repository_id,attribute.ref=assertion.ref,attribute.environment=assertion.environment" \
    --attribute-condition="assertion.repository_id == '${GITHUB_REPOSITORY_ID}' && assertion.ref == 'refs/heads/main' && assertion.environment == 'test'"
fi
POOL_ID="projects/${PROJECT_NUMBER}/locations/global/workloadIdentityPools/${POOL}"
g iam service-accounts add-iam-policy-binding "$SA_EMAIL" \
  --role=roles/iam.workloadIdentityUser \
  --member="principalSet://iam.googleapis.com/${POOL_ID}/attribute.repository_id/${GITHUB_REPOSITORY_ID}" \
  >/dev/null

cat <<EOF

Valmis. Lisää GitHubissa repon asetuksiin (Settings > Environments > test) nämä muuttujat
(Variables, eivät salaisuuksia):

GCP_PROJECT_ID=${PROJECT_ID}
GCP_REGION=${REGION}
GCP_WIF_PROVIDER=${POOL_ID}/providers/${PROVIDER}
GCP_DEPLOYER_SA=${SA_EMAIL}
EOF
