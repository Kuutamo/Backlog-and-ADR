# Testiympäristö: julkaisu, käyttäjät ja ylläpito (D-03–D-06, D-11, ADR-012–ADR-014)

Testiympäristö on Google Cloudissa: Cloud Run -palvelu `backlog-test`, Cloud SQL -tietokanta `backlog` ja kirjautuminen IAP:llä. Infra on määritelty kansiossa [`infra/`](../../infra/) OpenTofulla. Projektin perustaminen: [gcp-alustus.md](gcp-alustus.md).

## Julkaisu

Jokainen merge päähaaraan julkaistaan automaattisesti ([ADR-014](../adr/0014-automaattinen-julkaisu.md)). Merge on siis julkaisupäätös: tarkista PR:ssä myös infran muutokset ja migraatiot, koska niitä ei hyväksytä enää erikseen.

1. Mergeä PR. Päähaaran CI käynnistyy.
2. Kun CI menee läpi, työnkulku **Julkaisu testiympäristöön** käynnistyy itse. Jos CI kaatuu, mitään ei julkaista.
3. Työnkulku
   1. päättää jobissa *Päätä, julkaistaanko*, julkaistaanko ajo: vain päähaaran onnistunut CI-ajo kelpaa, ja vain jos päähaarassa ei ole uudempaa commitia. Syy näkyy ajon yhteenvedossa. Jos ajoa ei julkaista, julkaisujob näkyy ohitettuna.
   2. kirjautuu Google Cloudiin Workload Identity Federationilla,
   3. luo tai päivittää infran OpenTofulla (`tofu plan` näkyy lokissa ennen `apply`-vaihetta),
   4. buildaa kuvat ja työntää ne Artifact Registryyn commitin SHA:lla,
   5. ajaa migraatiot Cloud Run Jobilla `migrate`,
   6. julkaisee uuden revision. Revisio ottaa liikenteen vastaan vasta, kun backendin `/health` vastaa eli tietokantayhteys toimii.
   7. ajaa savutestin julkaistua osoitetta vastaan IAP:n läpi (ks. alla). Jos savutesti epäonnistuu, liikenne palautetaan automaattisesti edelliselle revisiolle ja julkaisu kaatuu.
4. Osoite ja savutestin tulos näkyvät työnkulun yhteenvedossa ja ympäristön `test` sivulla.

### Julkaisu käsin

Käsin julkaistaan, kun julkaisu epäonnistui muusta syystä kuin koodin takia (esim. häiriö Google Cloudissa): **Actions > Julkaisu testiympäristöön > Run workflow**, haaraksi `main`. Päähaaran uusimman commitin CI:n on oltava vihreä. GitHubin mobiilisovelluksessa painiketta ei ole, joten avaa sivu selaimessa.

Automaattisen julkaisun voi keskeyttää: **Actions > Julkaisu testiympäristöön > ⋯ > Disable workflow**. Se poistaa käytöstä myös käsin julkaisun, kunnes valitset **Enable workflow**.

### Savutesti (D-11, ADR-013)

Savutesti ([`scripts/src/tools/deployed_smoke.py`](../../scripts/src/tools/deployed_smoke.py)) kutsuu palvelua palvelutilin `backlog-smoke` nimissä. Tunnus on palvelutilin allekirjoittama JWT, joten avaimia ei tarvita. Testi tarkistaa, että etusivu ja `/api/health` vastaavat, ja tallentaa ja lukee tarinan ja ADR:n frontendin kautta.

- Tarina `[Savutesti] <commit>` poistetaan heti, myös epäonnistuneen testin jälkeen.
- ADR:iä ei voi poistaa, joten testi muokkaa aina samaa ehdotettua ADR:ää **[Savutesti] Julkaisun tarkistus**. Älä hyväksy tai muokkaa sitä. Jos se on hyväksytty, testi luo uuden.

Ensimmäisellä julkaisulla tämän muutoksen jälkeen savutesti voi odottaa useita minuutteja, koska uusien IAM-oikeuksien voimaantulo kestää. Työnkulku yrittää tunnuksen allekirjoitusta enintään 10 minuuttia ja savutesti IAP:n läpi pääsyä enintään 7 minuuttia.

Jos savutesti epäonnistuu, yhteenvedossa lukee *Savutesti epäonnistui: liikenne palautettu*, ja virheen syy näkyy vaiheen **Savutesti IAP:n läpi** lokissa. Korjaa vika ja mergeä korjaus: onnistunut julkaisu ohjaa liikenteen taas uusimmalle versiolle.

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

Julkaisutyönkulku tekee saman automaattisesti, jos savutesti epäonnistuu. Seuraava julkaisu ohjaa liikenteen uusimmalle revisiolle (`update-traffic --to-latest`). Käsin samaan pääsee komennolla:

```bash
gcloud run services update-traffic backlog-test --region=europe-north1 --project=<projektin-tunniste> \
  --to-latest
```

Migraatioita ei peruta, joten edellisen version on toimittava uuden skeeman kanssa.

## Kustannusten säästö

Tietokanta maksaa suurimman osan (noin 10 € kuukaudessa). Kun testausta ei ole, sen voi pysäyttää; silloin maksetaan vain tallennuksesta:

```bash
gcloud sql instances patch backlog --activation-policy=NEVER --project=<projektin-tunniste>   # pysäytä
gcloud sql instances patch backlog --activation-policy=ALWAYS --project=<projektin-tunniste>  # käynnistä
```

## Ympäristön purku

Kun testaus päättyy: aseta `infra/variables.tf`:ssä `deletion_protection`-oletus arvoon `false`, julkaise kerran ja aja sitten Cloud Shellissä `infra`-kansiossa `tofu init -backend-config="bucket=<projektin-tunniste>-tofu-state"` ja `tofu destroy -var=project_id=<projektin-tunniste> -var=image_tag=x`. Lopuksi projektin voi poistaa konsolista (**IAM & Admin > Settings > Shut down**).
