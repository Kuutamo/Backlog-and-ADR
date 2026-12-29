"""GCP-alustusskriptin testit (D-03, ADR-012).

Skripti ajetaan oikeasti, mutta PATH:iin laitetaan valegcloud, joka kirjaa kutsut eikä ota
yhteyttä Googleen. Näin tarkistetaan, mitä skripti tekisi oikealle projektille.
"""

import os
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "infra" / "bootstrap.sh"
PROJECT_ID = "backlog-testi"
PROJECT_NUMBER = "123456789"

# Valegcloud: kirjaa jokaisen kutsun omalle rivilleen. describe-kutsut epäonnistuvat, ellei
# FAKE_EXISTING ole asetettu, eli resurssit näyttävät puuttuvan. Projektinumero palautetaan aina.
FAKE_GCLOUD = f"""#!/usr/bin/env bash
echo "$*" >> "$FAKE_LOG"
if [[ "$*" == "projects describe"*"projectNumber"* ]]; then
  echo "{PROJECT_NUMBER}"
  exit 0
fi
if [[ "$*" == *" describe "* || "$*" == *" describe" ]]; then
  [[ -n "${{FAKE_EXISTING:-}}" ]] && exit 0 || exit 1
fi
exit 0
"""


def _run(tmp_path: Path, *, existing: bool = False, **env: str) -> tuple[int, str, list[str]]:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    gcloud = bin_dir / "gcloud"
    gcloud.write_text(FAKE_GCLOUD)
    gcloud.chmod(0o755)
    log = tmp_path / "gcloud.log"
    log.write_text("")

    run_env = {
        "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        "HOME": str(tmp_path),
        "FAKE_LOG": str(log),
        **env,
    }
    if existing:
        run_env["FAKE_EXISTING"] = "1"
    result = subprocess.run(
        ["bash", str(SCRIPT)],
        env=run_env,
        capture_output=True,
        text=True,
        check=False,
    )
    calls = [line for line in log.read_text().splitlines() if line]
    return result.returncode, result.stdout + result.stderr, calls


def _calls_with(calls: list[str], *parts: str) -> list[str]:
    return [call for call in calls if all(part in call for part in parts)]


def test_project_id_is_required(tmp_path: Path) -> None:
    code, output, calls = _run(tmp_path)
    assert code != 0
    assert "PROJECT_ID" in output
    assert calls == []


@pytest.fixture
def fresh_run(tmp_path: Path) -> tuple[int, str, list[str]]:
    return _run(tmp_path, PROJECT_ID=PROJECT_ID)


def test_succeeds_for_new_project(fresh_run: tuple[int, str, list[str]]) -> None:
    code, output, _ = fresh_run
    assert code == 0, output


def test_every_call_targets_the_given_project(fresh_run: tuple[int, str, list[str]]) -> None:
    _, _, calls = fresh_run
    assert calls
    for call in calls:
        targets_project = f"--project={PROJECT_ID}" in call
        assert targets_project or call.startswith(f"projects describe {PROJECT_ID}")


def test_enables_required_apis(fresh_run: tuple[int, str, list[str]]) -> None:
    _, _, calls = fresh_run
    enabled = " ".join(_calls_with(calls, "services enable"))
    for api in [
        "run.googleapis.com",
        "sqladmin.googleapis.com",
        "iap.googleapis.com",
        "artifactregistry.googleapis.com",
        "secretmanager.googleapis.com",
        "iamcredentials.googleapis.com",
        "sts.googleapis.com",
        "compute.googleapis.com",
        "servicenetworking.googleapis.com",
        "cloudresourcemanager.googleapis.com",
    ]:
        assert api in enabled


def test_state_bucket_is_in_eu_with_versioning(fresh_run: tuple[int, str, list[str]]) -> None:
    _, _, calls = fresh_run
    created = _calls_with(calls, "storage buckets create", f"gs://{PROJECT_ID}-tofu-state")
    assert len(created) == 1
    assert "--location=europe-north1" in created[0]
    assert "--uniform-bucket-level-access" in created[0]
    assert "--public-access-prevention" in created[0]
    assert _calls_with(calls, "storage buckets update", "--versioning")


def test_wif_provider_trusts_only_main_branch_deployments(
    fresh_run: tuple[int, str, list[str]],
) -> None:
    _, _, calls = fresh_run
    providers = _calls_with(calls, "workload-identity-pools providers create-oidc")
    assert len(providers) == 1
    provider = providers[0]
    assert "--issuer-uri=https://token.actions.githubusercontent.com" in provider
    # Repon numeerinen tunniste ei muutu, vaikka repo nimettäisiin uudelleen tai poistettaisiin
    # ja samanniminen luotaisiin tilalle. Haara ja ympäristö rajaavat pois muiden haarojen
    # työnkulut, jotka ohittaisivat PR:n ja CI:n.
    assert (
        "--attribute-condition=assertion.repository_id == '1467698334'"
        " && assertion.ref == 'refs/heads/main'"
        " && assertion.environment == 'test'"
    ) in provider


def test_deployer_can_be_impersonated_only_from_this_repository(
    fresh_run: tuple[int, str, list[str]],
) -> None:
    _, _, calls = fresh_run
    bindings = _calls_with(
        calls, "iam service-accounts add-iam-policy-binding", "roles/iam.workloadIdentityUser"
    )
    assert len(bindings) == 1
    assert (
        f"principalSet://iam.googleapis.com/projects/{PROJECT_NUMBER}/locations/global/"
        "workloadIdentityPools/github/attribute.repository_id/1467698334"
    ) in bindings[0]


def test_no_service_account_keys_are_created(fresh_run: tuple[int, str, list[str]]) -> None:
    _, _, calls = fresh_run
    assert _calls_with(calls, "keys create") == []


def test_prints_values_for_github_environment(fresh_run: tuple[int, str, list[str]]) -> None:
    _, output, _ = fresh_run
    assert f"GCP_PROJECT_ID={PROJECT_ID}" in output
    assert (
        f"GCP_WIF_PROVIDER=projects/{PROJECT_NUMBER}/locations/global/"
        "workloadIdentityPools/github/providers/github-actions"
    ) in output
    assert f"GCP_DEPLOYER_SA=deployer@{PROJECT_ID}.iam.gserviceaccount.com" in output


def test_rerun_does_not_recreate_existing_resources(tmp_path: Path) -> None:
    code, output, calls = _run(tmp_path, existing=True, PROJECT_ID=PROJECT_ID)
    assert code == 0, output
    assert _calls_with(calls, " create") == []
