# Backlog-and-ADR

Harjoitusprojekti: **backlog-työkalu** tuotteen hallintaan ja **arkkitehtuuripäätösten (ADR) rekisteri**, rakennettuna ammattimaisella kehitysprosessilla Clauden kanssa.

Suunnitelma, backlog ja päätökset elävät Notionissa. Päätökset kirjataan myös repoon kansioon [`docs/adr/`](docs/adr/).

## Teknologiat

Python ja FastAPI (backend), React ja TypeScript (frontend), PostgreSQL, Python-skriptit. Perustelut: [ADR-001](docs/adr/0001-teknologiapino.md).

```
backend/    FastAPI-sovellus, moduulit backlog ja adr
frontend/   React-sovellus (Vite)
scripts/    Python-apuskriptit
docs/adr/   Arkkitehtuuripäätökset
```

## Käynnistys

Vaatimukset: [uv](https://docs.astral.sh/uv/), Node.js 22, Docker.

```bash
make install   # riippuvuudet
make dev       # tietokanta, backend (http://localhost:8000/docs) ja frontend (http://localhost:5173)
make types     # generoi frontendin tyypit backendin OpenAPI-kuvauksesta
make check     # samat tarkistukset kuin CI
```

## Konttikuvat

Sovellus julkaistaan kahtena konttikuvana serverless-konttialustalle, pilvipalveluntarjoajasta riippumatta ([ADR-011](docs/adr/0011-kontitus-ja-pilviriippumaton-julkaisu.md)). Kuvien ajamiseen riittää Docker.

```bash
make up            # koko sovellus kuvista taustalle, tuotannon kaltaisesti: http://localhost:8080
make down          # pysäytä (tietokannan data säilyy)
make smoke-images  # buildaa kuvat ja aja savutesti niitä vastaan
```

`make up` sopii tuotannon kaltaiseen testaukseen ilman julkaisua palvelimelle. Kehitykseen `make dev` on nopeampi, koska koodimuutokset näkyvät heti ilman kuvien buildia. Ne käyttävät samoja portteja (5432 ja 8000), joten aja vain toista kerrallaan.

| Kuva | Dockerfile | Ympäristömuuttujat |
|---|---|---|
| Backend | `backend/Dockerfile` (build-konteksti repon juuri) | `DATABASE_URL` (pakollinen), `PORT` (oletus 8000) |
| Frontend | `frontend/Dockerfile` | `API_URL` (backendin osoite, pakollinen), `PORT` (oletus 8080) |

Migraatiot ajetaan backendin kuvalla ennen uuden version käyttöönottoa: `alembic -c /app/alembic.ini upgrade head`.

## Testiympäristö Google Cloudissa

Testiympäristö pystytetään Google Cloudiin: Cloud Run, Cloud SQL ja kirjautuminen IAP:llä ([ADR-012](docs/adr/0012-julkaisualusta-google-cloud.md)). Projektin kertaluonteinen perustaminen: [docs/julkaisu/gcp-alustus.md](docs/julkaisu/gcp-alustus.md). Jokainen merge päähaaraan julkaistaan automaattisesti, kun CI on vihreä ([ADR-014](docs/adr/0014-automaattinen-julkaisu.md)). Julkaisu ajaa savutestin IAP:n läpi ja palauttaa epäonnistuessa edellisen version ([ADR-013](docs/adr/0013-julkaisun-savutesti-iapn-lapi.md)). Julkaisu, testikäyttäjät ja ylläpito: [docs/julkaisu/testiymparisto.md](docs/julkaisu/testiymparisto.md).

## ADR:ien vienti Markdowniksi

Sovellukseen tallennetut ADR:t saa Markdown-tiedostoiksi, yhden tiedoston jokaista ADR:ää kohden (`0001-otsikko.md`, sama muoto kuin `docs/adr/`). ADR:t numeroidaan projekteittain, joten vienti tehdään yhdestä projektista kerrallaan ([ADR-017](docs/adr/0017-projektit.md)). Skripti lukee ADR:t rajapinnasta, joten backendin pitää olla käynnissä (`make dev`).

```bash
make export-adrs                                  # Backlog-and-ADR kansioon adr-vienti/
make export-adrs PROJECT=uto OUT=../uto/docs/adr  # Uton ADR:t pelin repoon
```

Jos ADR:n otsikko on muuttunut, saman numeron vanha tiedosto korvataan. Muihin kansion tiedostoihin skripti ei koske.

## Työskentelytapa

1. Tarina valitaan Notionin backlogista ja siirretään tilaan "Työn alla".
2. Haara tarinan tunnisteella: `feature/B-01-lyhyt-kuvaus`.
3. Ensin testit hyväksymiskriteereistä, sitten toteutus.
4. Pull request, jonka CI tarkistaa (ruff, mypy, import-linter, pytest, ESLint, Prettier, Vitest, build ja generoitujen tyyppien ajantasaisuus). Jos backendin rajapinta muuttuu, aja `make types` ja commitoi tulokset ([ADR-008](docs/adr/0008-rajapintatyyppien-generointi.md)).
5. Katselmointi ja squash merge päähaaraan. Merge julkaistaan testiympäristöön automaattisesti.
6. Tarina merkitään valmiiksi, ja merkittävä valinta kirjataan ADR:ksi.

Clauden kanssa työskennellessä repon Stop-hook ajaa `make check` -komennon ennen kuin Claude saa lopettaa ja nostaa esiin testien heikentämisen merkit ([ADR-010](docs/adr/0010-testien-pakotus.md)).

Commit-viestit [Conventional Commits](https://www.conventionalcommits.org/) -muodossa.

## Lisenssi

[MIT](LICENSE)
