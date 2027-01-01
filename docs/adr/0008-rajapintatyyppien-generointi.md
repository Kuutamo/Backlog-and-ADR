# ADR-008: Rajapintatyyppien generointi OpenAPI-kuvauksesta

- **Tila:** Hyväksytty (2027-01-01)
- **Päivämäärä:** 2026-12-01, päivitetty 2026-12-14 (generointityökalu vaihdettu Orvaliin)

## Konteksti

ADR-001 linjasi, että frontendin TypeScript-tyypit generoidaan backendin OpenAPI-kuvauksesta. Sprintti 1:ssä tyypit kirjoitettiin käsin (B-01, A-01), joten backendin muutos saattoi rikkoa frontendin ilman, että mikään tarkistus huomasi sen. T-02 toteuttaa periaatteen, ja tässä ADR:ssä kirjataan, millä työkalulla ja miten.

Ensimmäinen toteutus käytti `openapi-typescript`-työkalua. Se rakentaa tyypit TypeScriptin kääntäjärajapinnalla (`ts.factory`), jota TypeScript 7:n natiivissa paketissa ei enää ole, ja vaatii siksi TypeScript 5:n. Generointi esti näin TypeScriptin päivityksen (Dependabotin PR #17). Tyyppien pitää pysyä päivitettävinä backendin mukaisiksi riippumatta siitä, mitä TypeScript-versiota frontend käyttää.

## Päätös

- **Vienti:** `api.openapi_export` kirjoittaa FastAPI-sovelluksen OpenAPI-kuvauksen tiedostoon `frontend/openapi.json`. Palvelinta tai tietokantaa ei tarvita.
- **Generointi:** Orval tuottaa kuvauksesta pelkät skeematyypit kansioon `frontend/src/api/model/`, yksi tiedosto skeemaa kohden. Asiakaskoodia ei generoida. Asetukset ovat tiedostossa `frontend/orval.config.js`. Rajapinta-asiakkaat (`stories.ts`, `adrs.ts`) nimeävät niistä omat tyyppinsä, esim. `Story = StoryRead`.
- **Riippumattomuus TypeScript-versiosta:** generointityökalu ei saa käyttää TypeScriptin kääntäjärajapintaa eikä vaatia tiettyä TypeScript-versiota. Orval tuottaa koodin tekstipohjista, eikä se riipu `typescript`-paketista lainkaan.
- **Yksi komento:** `make types` ajaa molemmat vaiheet ja muotoilee tulokset Prettierillä.
- **Generoidut tiedostot commitoidaan.** Rajapintamuutos näkyy näin PR:n diffissä sekä skeemana että tyyppeinä, ja frontendin build ei tarvitse Pythonia.
- **Tarkistus:** `make check-types` generoi tiedostot uudelleen ja epäonnistuu, jos ne eroavat commitoiduista tai jos generoituja tiedostoja on tullut lisää tai poistunut. Se on osa `make check`ia, ja CI ajaa sen omassa jobissaan, koska siinä tarvitaan sekä Python että Node.

## Harkitut vaihtoehdot

- **`openapi-typescript` (alkuperäinen valinta):** tuottaa yhden `.d.ts`-tiedoston ja polkujen tyypit, mutta sitoo frontendin TypeScript 5:een, koska se käyttää kääntäjärajapintaa.
- **`@hey-api/openapi-ts` ja `swagger-typescript-api`:** rakentavat koodin samalla kääntäjärajapinnalla tai vaativat tietyn TypeScript-version, joten ongelma säilyisi.
- **Generoidut tiedostot vain buildissa, ei versionhallinnassa:** ei vanhentuneita tiedostoja, mutta frontendin build ja editorin tyyppitarkistus vaatisivat Python-ympäristön, eikä rajapintamuutos näkyisi katselmoinnissa.
- **Tyypitetty asiakaskirjasto (`openapi-fetch`, Orval tai openapi-generator):** korvaisi myös käsin kirjoitetut fetch-funktiot, mutta tuo ajonaikaisen riippuvuuden tai paljon generoitua koodia. Kahdelle resurssille pelkät tyypit riittävät, ja asiakaskirjasto voidaan ottaa käyttöön myöhemmin samasta skeemasta.
- **Kuvauksen haku käynnissä olevasta palvelimesta (`/openapi.json`):** vaatisi tietokannan ja palvelimen käynnistyksen pelkkää generointia varten.

## Seuraukset

Backendin skeemamuutoksen jälkeen kehittäjä ajaa `make types` ja commitoi tulokset, muuten CI epäonnistuu. Polut generoiduissa tyypeissä ovat backendin polkuja (`/stories`); frontendin `/api`-etuliite tulee kehityspalvelimen välityksestä, joten asiakkaat käyttävät tyypeistä vain skeemoja.

Enum-skeemoista Orval tuottaa tyypin lisäksi samannimisen vakio-olion (`as const`), joten generoidussa koodissa on myös pieniä ajonaikaisia arvoja. Polkujen ja operaatioiden tyyppejä ei enää generoida, koska asiakkaat käyttävät vain skeemoja.

Generointi ei enää estä TypeScript 7:ään siirtymistä. Siirtymä odottaa kuitenkin, kunnes `typescript-eslint` tukee TypeScript 7:ää, joten frontend pysyy toistaiseksi TypeScript 6.0:ssa. Se on uusin versio, jota `typescript-eslint` tukee (`<6.1.0`). Nosto 5.9:stä 6.0:aan tehtiin 1.1.2027, ja Dependabotin TypeScript 7 -PR #43 suljettiin.
