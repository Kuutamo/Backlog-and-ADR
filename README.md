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

## Tuotantoajo omalla koneella

Vaatimuksena vain Docker. Ratkaisu ja perustelut: [ADR-009](docs/adr/0009-tuotantoajo-omaan-kayttoon.md).

```bash
cp .env.example .env    # vaihda salasana, tarkista BACKUP_UID ja BACKUP_GID (id -u, id -g)
make prod               # buildaa ja käynnistää: http://127.0.0.1:8080, rajapinta /api/docs
make prod-down          # pysäyttää (tiedot ja kopiot säilyvät)
make prod-logs          # lokit
```

Varmuuskopiot otetaan automaattisesti kerran vuorokaudessa kansioon `backups/`, ja 14 uusinta säilytetään. Siirrä ne myös koneen ulkopuolelle.

```bash
make backup                                        # kopio heti
make restore FILE=backlog-20261201T120000Z.dump    # palauttaa kopion (korvaa nykyiset tiedot)
make export-adrs                                   # ADR:t Markdowniksi kansioon adr-vienti/ (A-05)
make prod-smoke                                    # testaa käynnistyksen, kopion, palautuksen ja viennin
```

## Työskentelytapa

1. Tarina valitaan Notionin backlogista ja siirretään tilaan "Työn alla".
2. Haara tarinan tunnisteella: `feature/B-01-lyhyt-kuvaus`.
3. Ensin testit hyväksymiskriteereistä, sitten toteutus.
4. Pull request, jonka CI tarkistaa (ruff, mypy, import-linter, pytest, ESLint, Prettier, Vitest, build ja generoitujen tyyppien ajantasaisuus). Jos backendin rajapinta muuttuu, aja `make types` ja commitoi tulokset ([ADR-008](docs/adr/0008-rajapintatyyppien-generointi.md)).
5. Katselmointi ja squash merge päähaaraan.
6. Tarina merkitään valmiiksi, ja merkittävä valinta kirjataan ADR:ksi.

Commit-viestit [Conventional Commits](https://www.conventionalcommits.org/) -muodossa.

## Lisenssi

[MIT](LICENSE)
