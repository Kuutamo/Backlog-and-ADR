# ADR-008: Rajapintatyyppien generointi OpenAPI-kuvauksesta

- **Tila:** Ehdotettu
- **Päivämäärä:** 2026-12-01

## Konteksti

ADR-001 linjasi, että frontendin TypeScript-tyypit generoidaan backendin OpenAPI-kuvauksesta. Sprintti 1:ssä tyypit kirjoitettiin käsin (B-01, A-01), joten backendin muutos saattoi rikkoa frontendin ilman, että mikään tarkistus huomasi sen. T-02 toteuttaa periaatteen, ja tässä ADR:ssä kirjataan, millä työkalulla ja miten.

## Päätös

- **Vienti:** `api.openapi_export` kirjoittaa FastAPI-sovelluksen OpenAPI-kuvauksen tiedostoon `frontend/openapi.json`. Palvelinta tai tietokantaa ei tarvita.
- **Generointi:** `openapi-typescript` tuottaa kuvauksesta pelkät tyypit tiedostoon `frontend/src/api/schema.d.ts`. Rajapinta-asiakkaat (`stories.ts`, `adrs.ts`) nimeävät niistä omat tyyppinsä, esim. `Story = components["schemas"]["StoryRead"]`.
- **Yksi komento:** `make types` ajaa molemmat vaiheet ja muotoilee tulokset Prettierillä.
- **Generoidut tiedostot commitoidaan.** Rajapintamuutos näkyy näin PR:n diffissä sekä skeemana että tyyppeinä, ja frontendin build ei tarvitse Pythonia.
- **Tarkistus:** `make check-types` generoi tiedostot uudelleen ja epäonnistuu, jos ne eroavat commitoiduista. Se on osa `make check`ia, ja CI ajaa sen omassa jobissaan, koska siinä tarvitaan sekä Python että Node.

## Harkitut vaihtoehdot

- **Generoidut tiedostot vain buildissa, ei versionhallinnassa:** ei vanhentuneita tiedostoja, mutta frontendin build ja editorin tyyppitarkistus vaatisivat Python-ympäristön, eikä rajapintamuutos näkyisi katselmoinnissa.
- **Tyypitetty asiakaskirjasto (`openapi-fetch`, Orval tai openapi-generator):** korvaisi myös käsin kirjoitetut fetch-funktiot, mutta tuo ajonaikaisen riippuvuuden tai paljon generoitua koodia. Kahdelle resurssille pelkät tyypit riittävät, ja asiakaskirjasto voidaan ottaa käyttöön myöhemmin samasta skeemasta.
- **Kuvauksen haku käynnissä olevasta palvelimesta (`/openapi.json`):** vaatisi tietokannan ja palvelimen käynnistyksen pelkkää generointia varten.

## Seuraukset

Backendin skeemamuutoksen jälkeen kehittäjä ajaa `make types` ja commitoi tulokset, muuten CI epäonnistuu. Polut generoiduissa tyypeissä ovat backendin polkuja (`/stories`); frontendin `/api`-etuliite tulee kehityspalvelimen välityksestä, joten asiakkaat käyttävät tyypeistä vain skeemoja.
