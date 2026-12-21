# ADR-013: Julkaisun savutesti IAP:n läpi ja automaattinen palautus

- **Tila:** Hyväksytty
- **Päivämäärä:** 2026-12-21

## Konteksti

Testiympäristö on IAP:n takana (ADR-012). Backendin startup probe estää revisiota ottamasta liikennettä, jos `/health` ei vastaa, mutta se ei kerro, toimiiko sovellus käyttäjän kannalta: etusivu, frontendin välityspalvelin ja tallennus tietokantaan. D-11 vaatii, että julkaisutyönkulku ajaa savutestin julkaistua osoitetta vastaan IAP:n läpi, savutestin data ei sekoitu testikäyttäjien dataan ja epäonnistunut savutesti kaataa julkaisun näkyvästi.

IAP päästää läpi vain tunnistetut kutsujat. Projektissa on itse luotu IAP:n OAuth-asiakas (ADR-012, [ohje](../julkaisu/testiymparisto.md)). Googlen ohjeen mukaan OIDC-tunnus, jonka yleisö on Cloud Run -osoite, hylätään. OIDC-tunnus vaatisi yleisöksi OAuth-asiakkaan tunnuksen, joka pitäisi tuoda GitHubiin ([Programmatic authentication](https://docs.cloud.google.com/iap/docs/authentication-howto)).

## Päätös

1. **Savutestillä on oma palvelutili `backlog-smoke`.** Sillä on vain rooli `roles/iap.httpsResourceAccessor` palveluun `backlog-test`. Julkaisun palvelutili `deployer` saa roolin `roles/iam.serviceAccountTokenCreator` vain tähän palvelutiliin, ei koko projektiin. Molemmat määritellään OpenTofulla (`infra/smoke.tf`).
2. **Tunnus on savutestin palvelutilin allekirjoittama JWT.** Sen `aud` on palvelun osoite + `/*`, ja se on voimassa 30 minuuttia. Työnkulku allekirjoittaa sen komennolla `gcloud iam service-accounts sign-jwt`. Avaimia ei luoda, eikä OAuth-asiakkaan tunnusta tarvita GitHubissa.
3. **Savutesti on Python-skripti, joka käyttää vain standardikirjastoa** (`scripts/src/tools/deployed_smoke.py`). Se ajetaan ilman virtuaaliympäristöä, ja sen testit ajetaan valepalvelinta vastaan `make check` -komennolla. Skripti odottaa ensin, että IAP päästää läpi ja sovellus vastaa (uuden IAM-oikeuden voimaantulo voi kestää minuutteja), ja tallentaa sitten tarinan ja ADR:n kuten kuvien savutesti.
4. **Savutestin data tunnistetaan etuliitteestä `[Savutesti]`.** Tarina poistetaan aina, myös epäonnistuneen testin jälkeen. ADR:iä ei poisteta (ADR-005), joten savutesti käyttää yhtä ehdotettua ADR:ää `[Savutesti] Julkaisun tarkistus` ja muokkaa sitä joka julkaisulla. Jos joku on hyväksynyt sen, luodaan uusi.
5. **Epäonnistunut savutesti palauttaa liikenteen automaattisesti** revisiolle, joka palveli ennen julkaisua, ja kaataa julkaisun. Syy näkyy virheenä ja työnkulun yhteenvedossa. Seuraava julkaisu ohjaa liikenteen taas uusimmalle revisiolle (`update-traffic --to-latest`). OpenTofu ei hallitse liikennettä (`ignore_changes = [traffic]`), jotta `apply` ei siirrä sitä palautuksen jälkeen takaisin rikkinäiselle revisiolle.

## Harkitut vaihtoehdot

- **Google-allekirjoitettu OIDC-tunnus (`id_token`):** vakiotapa, mutta yleisöksi tarvittaisiin IAP:n OAuth-asiakkaan tunnus. Se pitäisi tallentaa GitHubin ympäristöön ja päivittää, jos asiakas luodaan uudelleen.
- **Julkaisun palvelutili kutsuu itse:** yksi palvelutili vähemmän, mutta laajoilla oikeuksilla toimiva `deployer` saisi myös pääsyn sovellukseen. Erillinen tili näkyy IAP:n lokeissa omana kutsujanaan.
- **Uusi revisio ilman liikennettä (`--no-traffic`) ja savutesti revision tagiosoitetta vastaan:** rikkinäinen versio ei palvelisi hetkeäkään. Tagiosoite on eri osoite, ja sen yhteispeli IAP:n kanssa pitäisi selvittää. Voidaan ottaa käyttöön myöhemmin, kun julkaisu on automaattinen (D-05).
- **Savutesti bash-skriptinä kuten paikalliset savutestit:** yhtenäinen, mutta ADR:n uudelleenkäytön ja siivouksen logiikkaa olisi vaikea testata.

## Seuraukset

Rikkinäinen versio palvelee käyttäjiä vain savutestin ajan, enintään muutaman minuutin. Savutestin ADR näkyy testikäyttäjille ADR-listassa, mutta etuliite kertoo sen tarkoituksen. Migraatioita ei peruta palautuksessa, joten palautus toimii vain, jos edellinen versio toimii uuden skeeman kanssa. Migraatiot kannattaa siksi tehdä taaksepäin yhteensopiviksi. Ensimmäisessä julkaisussa ilman aiempaa revisiota palautusta ei voi tehdä, ja julkaisu vain kaatuu.
