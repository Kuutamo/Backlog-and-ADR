# Google Cloud -projektin perustaminen (D-03, ADR-012)

Tämä ohje tehdään kerran ennen kuin OpenTofu ja GitHub Actions voivat hallita testiympäristöä. Aikaa kuluu noin 30–45 minuuttia. Kaikki vaiheet tehdään selaimessa; omalle koneelle ei tarvitse asentaa mitään.

## 1. Laskutustili ja projekti

1. Kirjaudu osoitteeseen <https://console.cloud.google.com> Google-tililläsi.
2. Luo laskutustili: **Billing > Create account**. Uudella tilillä on yleensä kokeilukrediittiä 90 päiväksi.
3. Luo projekti: projektivalitsin ylhäällä > **New project**. Nimeksi esim. `backlog-and-adr-test`. Projektin tunniste (Project ID) näkyy nimen alla; tarvitset sitä seuraavissa vaiheissa.
4. Varmista, että projekti on liitetty laskutustiliin: **Billing > My projects**.

## 2. Budjetti ja hälytys

**Billing > Budgets & alerts > Create budget**: kohteeksi projekti, summaksi esim. 20 € kuukaudessa, hälytykset 50 %, 90 % ja 100 %. Hälytys tulee sähköpostiin. Budjetti ei pysäytä palveluita, se vain varoittaa.

## 3. Alustusskripti Cloud Shellissä

1. Avaa Cloud Shell konsolin oikeasta yläkulmasta (ikoni `>_`).
2. Aja:

   ```bash
   git clone https://github.com/Kuutamo/Backlog-and-ADR.git
   cd Backlog-and-ADR
   PROJECT_ID=<projektin-tunniste> bash infra/bootstrap.sh
   ```

Skripti ottaa tarvittavat rajapinnat käyttöön, luo OpenTofun tilabucketin, Workload Identity Federationin GitHub Actionsille ja palvelutilin `deployer`. Avaimia ei luoda. Skriptin voi ajaa uudelleen turvallisesti. Lopuksi se tulostaa neljä arvoa seuraavaa vaihetta varten.

## 4. GitHub-ympäristö `test`

GitHubissa repon **Settings > Environments > New environment**, nimeksi `test`.

- **Deployment branches and tags:** rajaa haaraan `main`.
- **Environment variables:** lisää skriptin tulostamat `GCP_PROJECT_ID`, `GCP_REGION`, `GCP_WIF_PROVIDER` ja `GCP_DEPLOYER_SA`. Ne eivät ole salaisuuksia, joten ne lisätään muuttujina (Variables).

## 5. IAP:n kirjautumisnäkymä

IAP tarvitsee OAuth-kirjautumisnäkymän. Projektissa ilman organisaatiota se määritetään konsolissa:

1. **Google Auth Platform > Branding**: sovelluksen nimi (esim. "Backlog ja ADR, testi") ja tukisähköposti.
2. **Audience**: valitse **External**, jotta organisaation ulkopuoliset Google-tilit (kuten Gmail) voivat kirjautua.

IAP kytketään Cloud Run -palveluun OpenTofulla. Ensimmäisen julkaisun jälkeen IAP:lle luodaan vielä oma OAuth-asiakas: ks. [testiymparisto.md](testiymparisto.md#iapn-oauth-asiakas-kerran-ensimmäisen-julkaisun-jälkeen).

## Mitä seuraavaksi

Kun vaiheet 1–5 on tehty, testiympäristö luodaan ja julkaistaan GitHub Actionsin julkaisupainikkeesta: [testiymparisto.md](testiymparisto.md).
