# ADR-012: Julkaisualusta Google Cloud (Cloud Run, Cloud SQL ja IAP)

- **Tila:** Hyväksytty
- **Päivämäärä:** 2026-12-18

## Konteksti

ADR-011 linjasi, että sovellus julkaistaan serverless-konteilla pilvipalveluntarjoajasta riippumatta, ja jätti alustan valinnan tarinalle D-01. Ensimmäinen tavoite on kirjautumisen takana oleva testiympäristö muutamalle testikäyttäjälle (D-03–D-07): sovelluksessa ei ole omaa kirjautumista (X-01), joten pääsy on rajattava alustan tasolla.

Ylläpitäjä tarvitsee työssään Google Cloud -kokemusta, eikä hänellä ole aiempia GCP-projekteja. Siksi alustaksi valitaan Google Cloud suoraan, ilman D-01:n alun perin suunnittelemaa laajaa kolmen pilven vertailua. Testikäyttäjillä on Google-tilit.

## Päätös

**Testiympäristö pystytetään Google Cloudiin alueelle europe-north1 (Hamina).** Data pysyy EU:ssa.

1. **Cloud Run, yksi monikonttipalvelu.** Frontendin kuva (nginx) ottaa liikenteen vastaan, ja backendin kuva on samassa instanssissa sivukonttina portissa 8000. Frontendin `API_URL` on `http://localhost:8000`. Konttikuvat ovat ADR-011:n kuvat sellaisinaan. Palvelu skaalautuu nollaan.
2. **Identity-Aware Proxy (IAP) suoraan Cloud Run -palvelussa**, ilman kuormantasaajaa. Vain käyttäjät, joilla on rooli `roles/iap.httpsResourceAccessor`, pääsevät sovellukseen tai rajapintaan. Testikäyttäjän lisäys ja poisto on yksi IAM-muutos ilman koodimuutosta (D-06). HTTPS tulee Cloud Runin `*.run.app`-osoitteesta.
3. **Cloud SQL for PostgreSQL 17** (`db-f1-micro`) vain yksityisellä IP-osoitteella. Cloud Run yltää siihen Direct VPC egressillä. Automaattiset päivittäiset varmuuskopiot (D-04).
4. **Secret Manager** säilyttää `DATABASE_URL`:n, joka annetaan backendille ympäristömuuttujana. Sovelluskoodiin ei tule Googlen SDK:ita (ADR-011).
5. **Migraatiot Cloud Run Jobina** backendin kuvalla ennen uuden revision käyttöönottoa (ADR-011).
6. **Artifact Registry** säilyttää kuvat commitin SHA:lla tunnistettuina.
7. **Infrastruktuuri koodina OpenTofulla** kansiossa `infra/`. Tila on versioidussa GCS-bucketissa, ei repossa (D-03).
8. **GitHub Actions kirjautuu Workload Identity Federationilla.** Luottamus rajataan tämän repon numeeriseen tunnisteeseen (`assertion.repository_id`), päähaaraan (`assertion.ref`) ja ympäristöön `test` (`assertion.environment`), ja julkaisu käyttää palvelutiliä `deployer`. Pitkäikäisiä avaimia ei luoda (D-05).
9. **Julkaisu käynnistetään aluksi käsin** GitHub Actionsin julkaisupainikkeesta päähaarasta. Automaattinen julkaisu mergestä otetaan käyttöön, kun prosessi on tuttu. *(Otettu käyttöön 2026-12-21, [ADR-014](0014-automaattinen-julkaisu.md).)*

Kertaluonteinen alustus (rajapinnat, tilabucket, Workload Identity ja palvelutili) tehdään skriptillä `infra/bootstrap.sh`, koska OpenTofu tarvitsee nämä ennen kuin se voi itse hallita ympäristöä. Ohje: [docs/julkaisu/gcp-alustus.md](../julkaisu/gcp-alustus.md).

## Harkitut vaihtoehdot

- **Azure Container Apps + Azure Database for PostgreSQL, ECS Fargate/Express Mode + RDS:** vastaavat ominaisuuksiltaan. Ei valittu, koska tavoitteena on GCP-osaaminen. ADR-011:n periaatteiden ansiosta vaihto on myöhemmin infrakoodin ja julkaisuputken muutos, ei sovelluksen.
- **IAP ulkoisen HTTPS-kuormantasaajan takana:** tukee omaa domainia ja Cloud Armoria, mutta maksaa noin 18 €/kk. Ei tarpeen testiympäristölle.
- **Kaksi Cloud Run -palvelua, backend vain sisäverkossa:** backendin ja frontendin voisi skaalata erikseen, mutta palveluiden välinen liikenne vaatisi VPC-reitityksen tai tunnistautumisen. Monikonttipalvelulla on yksi IAP-suojattu osoite.
- **Ulkoinen PostgreSQL-palvelu (esim. Neon):** halvempi, mutta tietokanta olisi julkisessa verkossa (D-04 kieltää).
- **Terraform:** sama kieli ja Google-provider, mutta OpenTofu on avoimen lähdekoodin lisenssillä ja yhtä pilviriippumaton.
- **Palvelutilin JSON-avain GitHubin salaisuutena:** yksinkertaisempi pystyttää, mutta pitkäikäinen avain voi vuotaa.

## Seuraukset

- Arvioitu kustannus on noin 12–15 € kuukaudessa, josta suurin osa on Cloud SQL. Cloud SQL -instanssin voi pysäyttää, kun testausta ei ole.
- Testikäyttäjät tarvitsevat Google-tilin. Muut tunnistautumistavat vaatisivat Identity Platformin.
- `db-f1-micro` on jaettu ydin ilman SLA:ta; se riittää testikäyttöön ja vaihdetaan infrakoodissa tarvittaessa.
- Ilman GCP-organisaatiota IAP:n OAuth-kirjautumisnäkymä määritetään ensimmäisellä kerralla konsolissa käsin.
- Julkaisun savutesti pitää ajaa IAP:n läpi palvelutilin tunnuksella; tapa ratkaistaan D-05:ssä.
- Julkaisun palvelutilillä on testiprojektissa laajat oikeudet (mm. `roles/editor`). Oikeudet kiristetään, kun resurssit vakiintuvat.
