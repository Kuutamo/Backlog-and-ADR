# Testiympäristö: julkaisu, käyttäjät ja ylläpito (D-03–D-06, ADR-012)

Testiympäristö on Google Cloudissa: Cloud Run -palvelu `backlog-test`, Cloud SQL -tietokanta `backlog` ja kirjautuminen IAP:llä. Infra on määritelty kansiossa [`infra/`](../../infra/) OpenTofulla. Projektin perustaminen: [gcp-alustus.md](gcp-alustus.md).

## Julkaisu

1. Varmista, että päähaaran CI on vihreä.
2. GitHubissa **Actions > Julkaisu testiympäristöön > Run workflow**, haaraksi `main`.
3. Työnkulku
   1. tarkistaa, että CI on vihreä tälle commitille,
   2. kirjautuu Google Cloudiin Workload Identity Federationilla,
   3. luo tai päivittää infran OpenTofulla (`tofu plan` näkyy lokissa ennen `apply`-vaihetta),
   4. buildaa kuvat ja työntää ne Artifact Registryyn commitin SHA:lla,
   5. ajaa migraatiot Cloud Run Jobilla `migrate`,
   6. julkaisee uuden revision. Revisio ottaa liikenteen vastaan vasta, kun backendin `/health` vastaa eli tietokantayhteys toimii.
4. Osoite näkyy työnkulun yhteenvedossa ja ympäristön `test` sivulla.

Ensimmäinen julkaisu kestää noin 15–20 minuuttia, koska Cloud SQL -instanssin luonti on hidas. Myöhemmät julkaisut kestävät muutaman minuutin.

### IAP:n OAuth-asiakas (kerran ensimmäisen julkaisun jälkeen)

Projektissa ilman organisaatiota IAP tarvitsee oman OAuth-asiakkaan, eikä sitä voi luoda koodista. Ilman sitä kirjautuminen päättyy virheeseen *Error code 11* ([IAP:n virhekoodit](https://docs.cloud.google.com/iap/docs/faq), [Googlen ohje](https://docs.cloud.google.com/iap/docs/oauth-client-creation)).

1. Konsolissa **APIs & Services > Credentials > Create credentials > OAuth client ID**, tyypiksi **Web application**, nimeksi esim. `iap-backlog-test`. Ota talteen Client ID ja Client secret.
2. Lisää asiakkaan kohtaan **Authorized redirect URIs** (ei *JavaScript origins*) osoite, jossa `CLIENT_ID` on oma Client ID, ja tallenna. Voimaantulo kestää muutamasta minuutista pidempään; sitä ennen kirjautuminen päättyy virheeseen *redirect_uri_mismatch*.

   ```
   https://iap.googleapis.com/v1/oauth/clientIds/CLIENT_ID:handleRedirect
   ```

3. Kytke asiakas palveluun Cloud Shellissä ja poista tiedosto heti:

   ```bash
   cat > iap.yaml <<'YAML'
   accessSettings:
     oauthSettings:
       clientId: CLIENT_ID
       clientSecret: CLIENT_SECRET
   YAML
   gcloud iap settings set iap.yaml --project=<projektin-tunniste> \
     --resource-type=cloud-run --region=europe-north1 --service=backlog-test
   rm iap.yaml
   ```

Client secretiä ei tarvitse säilyttää muualla: se on Googlen tallessa, ja sen voi tarvittaessa luoda Credentials-sivulla uudelleen. Sitä ei laiteta repoon eikä GitHubiin.

### Jos julkaisu kaatuu viestiin "cannot destroy ... without setting deletion_protection=false"

Edellinen julkaisu on keskeytynyt Cloud Run -palvelun tai migraatiojobin luonnin aikana, ja OpenTofu yrittää luoda ne uudelleen. Käynnistä julkaisu uudelleen niin, että valitset **Run workflow** -ikkunassa kohdan *Korjaa keskeytyneen luonnin jäljet*. Uusissa ympäristöissä tätä ei tarvita, koska Cloud Run -resursseilla ei ole poistosuojaa.

## Testikäyttäjät

Testikäyttäjät tarvitsevat Google-tilin. Lisääminen ja poisto ei vaadi koodimuutosta. Aja Cloud Shellissä (tai konsolissa **Cloud Run > backlog-test > Security > Edit policy**):

```bash
# Lisää
gcloud iap web add-iam-policy-binding --project=<projektin-tunniste> \
  --resource-type=cloud-run --service=backlog-test --region=europe-north1 \
  --member=user:etunimi.sukunimi@gmail.com --role=roles/iap.httpsResourceAccessor

# Poista
gcloud iap web remove-iam-policy-binding --project=<projektin-tunniste> \
  --resource-type=cloud-run --service=backlog-test --region=europe-north1 \
  --member=user:etunimi.sukunimi@gmail.com --role=roles/iap.httpsResourceAccessor
```

Lisää myös itsesi. Käyttäjälistaa ei pidetä repossa, koska repo on julkinen.

**Ohje testikäyttäjälle:** avaa testiympäristön osoite ja kirjaudu Google-tilillä, jonka osoitteen annoit. Kokeile tarinoiden ja ADR:ien luontia, muokkausta ja tilan vaihtoa, ja kerro havainnoista. Älä tallenna sovellukseen oikeita henkilötietoja tai luottamuksellista tietoa: kyseessä on testiympäristö.

## Paluu edelliseen versioon

Jokainen julkaisu on oma revisionsa. Liikenteen voi siirtää edelliselle revisiolle heti:

```bash
gcloud run revisions list --service=backlog-test --region=europe-north1 --project=<projektin-tunniste>
gcloud run services update-traffic backlog-test --region=europe-north1 --project=<projektin-tunniste> \
  --to-revisions=<edellisen-revision-nimi>=100
```

Seuraava julkaisu palauttaa liikenteen uusimmalle revisiolle. Migraatioita ei peruta automaattisesti.

## Kustannusten säästö

Tietokanta maksaa suurimman osan (noin 10 € kuukaudessa). Kun testausta ei ole, sen voi pysäyttää; silloin maksetaan vain tallennuksesta:

```bash
gcloud sql instances patch backlog --activation-policy=NEVER --project=<projektin-tunniste>   # pysäytä
gcloud sql instances patch backlog --activation-policy=ALWAYS --project=<projektin-tunniste>  # käynnistä
```

## Ympäristön purku

Kun testaus päättyy: aseta `infra/variables.tf`:ssä `deletion_protection`-oletus arvoon `false`, julkaise kerran ja aja sitten Cloud Shellissä `infra`-kansiossa `tofu init -backend-config="bucket=<projektin-tunniste>-tofu-state"` ja `tofu destroy -var=project_id=<projektin-tunniste> -var=image_tag=x`. Lopuksi projektin voi poistaa konsolista (**IAM & Admin > Settings > Shut down**).
