# ADR-011: Kontitus ja pilviriippumaton julkaisu

- **Tila:** Hyväksytty
- **Päivämäärä:** 2026-12-17

## Konteksti

Sovellus julkaistaan testikäyttäjille (Julkaisu-tuote, D-01–D-07). Julkaisun ei haluta sitovan sovellusta yhteen pilvipalveluntarjoajaan: alustan pitää voida olla esimerkiksi Google Cloud, Azure tai AWS. Sovellus on pieni (backend, frontend ja PostgreSQL), käyttäjiä on vähän, ja kustannusten pitää pysyä hallinnassa.

Siirrettävyyttä harkittiin myös Kubernetesin kautta, koska samat manifestit toimivat kaikkien pilvien hallinnoiduissa klustereissa (GKE, AKS, EKS).

## Päätös

**Julkaisu tehdään serverless-konteilla, ei Kubernetesilla.** Varsinainen alusta (esim. Cloud Run, Azure Container Apps tai ECS Fargate) valitaan D-01:ssä. Sovellus pidetään pilviriippumattomana näillä periaatteilla:

1. **Konttikuvat (OCI) ovat julkaisun yksikkö.** Sama kuva testataan CI:ssä ja julkaistaan mille tahansa alustalle.
2. **Asetukset tulevat ympäristömuuttujista**, eivät kuvasta: backend `DATABASE_URL` ja `PORT`, frontend `API_URL` ja `PORT`. Kuunneltava portti tulee `PORT`-muuttujasta, koska serverless-alustat antavat sen niin.
3. **Tietokanta on ulkoinen, tavallinen PostgreSQL.** Kehityskoneella se on Docker Composen kontti, julkaisussa pilven hallinnoitu PostgreSQL. Sovellus ei käytä pilvikohtaisia tietokantaominaisuuksia.
4. **Sovelluskoodissa ei ole pilvi-SDK:ita.** Pilvikohtaiset asiat (verkko, salaisuudet, tunnistautuminen, kuormantasaus) kuuluvat infrakoodiin ja julkaisuputkeen.

**Konttikuvat (D-02)**

- Kaksi kuvaa. Backend (`backend/Dockerfile`, build-konteksti repon juuri) asentaa riippuvuudet ja sovelluksen paketiksi uv:lla lukitiedoston mukaan; ajoaikaisessa kuvassa on vain virtuaaliympäristö ja migraatiot. Frontend (`frontend/Dockerfile`) buildataan Nodella ja jaetaan nginx-unprivileged-kuvasta, joka ohjaa `/api`-kutsut backendille kuten Viten kehitysproxy.
- Kumpikin kuva ajetaan ilman root-oikeuksia. Uvicorn käynnistetään `exec`illä, joten se saa SIGTERMin suoraan ja sammuu hallitusti.
- Migraatiot ajetaan backendin kuvalla omana komentonaan (`alembic -c /app/alembic.ini upgrade head`) ennen uuden version käyttöönottoa, ei sovelluksen käynnistyksessä. Näin useampi rinnakkainen instanssi ei aja niitä samanaikaisesti.
- Docker Composen profiili `app` käynnistää koko sovelluksen kuvista (tietokanta, migraatiot, backend, frontend). Ilman profiilia käynnistyy vain kehitystietokanta.
- Savutesti `scripts/smoke-test-images.sh` (`make smoke-images`, CI:n job "Konttikuvat") buildaa kuvat ja tarkistaa sovelluksen toiminnan niistä, `PORT`-muuttujan käytön ja ajon ilman root-oikeuksia. Lähdekoodia vastaan ajettava savutesti (`make smoke`) säilyy kehitysympäristön testinä.
- Kuvia ei vielä julkaista konttirekisteriin; se päätetään alustan valinnan (D-01) yhteydessä. Pohjakuvien päivitykset tulevat Dependabotilla (ADR-006).

## Harkitut vaihtoehdot

- **Kubernetes (GKE, AKS, EKS):** julkaisumäärittelyt siirtyvät pilvestä toiseen, mutta klusterin hallintakerros ja jatkuvasti käynnissä olevat solmut maksavat myös käyttämättöminä, ja klusterin päivitykset, ingress ja verkkosäännöt ovat jatkuvaa ylläpitoa. Täyttä siirrettävyyttä ei silti synny: kuormantasaaja, tietokantayhteys, salaisuudet ja tunnistautuminen ovat pilvikohtaisia myös Kubernetesissa. Kahden kontin sovellukselle kustannus on liian suuri suhteessa hyötyyn. Valinta voidaan arvioida uudelleen, jos kohdeympäristöt edellyttävät Kubernetesia tai palveluita tulee useita; tämän ADR:n kuvat ja periaatteet toimivat sellaisinaan myös Kubernetesissa.
- **Yksi kuva, jossa FastAPI jakaa myös frontendin:** yksi julkaistava yksikkö, mutta rajapinta pitäisi siirtää `/api`-polun alle ja backend ja frontend skaalautuisivat yhdessä.
- **Pilvikohtainen alusta suoraan (esim. pelkkä AWS):** yksinkertaisin aloittaa, mutta sitoo sovelluksen yhteen tarjoajaan.

## Seuraukset

- Alustan vaihto tarkoittaa julkaisuputken ja infrakoodin muuttamista, ei sovelluksen.
- CI:ssä on uusi job, joka buildaa kuvat ja ajaa savutestin niitä vastaan jokaisessa PR:ssä. Se pidentää putkea muutamalla minuutilla.
- Backendin asetuksissa on yhä kehitystietokannan oletusosoite (`localhost`). Julkaisussa `DATABASE_URL` on aina annettava; ilman sitä backend ei saa yhteyttä tietokantaan, ja readiness-tarkistus (`/health`) palauttaa 503.
- D-01:n alustavertailu rajataan serverless-konttialustoihin eri pilvistä.
