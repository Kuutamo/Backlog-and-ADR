# ADR-009: Tuotantoajo omaan käyttöön

- **Tila:** Ehdotettu
- **Päivämäärä:** 2026-12-01

## Konteksti

Työkaluja halutaan käyttää omassa työssä ja pitää ylläpidossa ennen kuin julkaisualusta valitaan (Notionin selvitystarina AWS-alustasta). Kehitysajo (`make dev`) vaatii uv:n, Noden ja kolme prosessia, eikä tietokannasta oteta kopioita. Tarvitaan ajo, joka käynnistyy yhdellä komennolla, säilyttää tiedot, ottaa varmuuskopiot automaattisesti ja josta ADR:t saa Markdown-tiedostoiksi (A-05).

## Päätös

**Yksi sovelluskuva**

- `Dockerfile` buildaa frontendin Node-vaiheessa ja asentaa backendin `uv.lock`ista ilman kehitysriippuvuuksia. Kuva ajetaan ei-root-käyttäjänä.
- `api.serve` tarjoilee buildatun frontendin juuresta ja rajapinnan polusta `/api`, samoin kuin Viten kehityspalvelin. Rajapinnan omat polut eivät muutu, joten kehitys, testit ja generoidut tyypit (ADR-008) käyttävät edelleen `api.main:app`ia.
- Migraatiot ajetaan kontin käynnistyessä ennen palvelinta, joten uusi versio päivittää skeeman itse.

**Compose omalla koneella**

- `compose.prod.yml` on erillään kehityksen `docker-compose.yml`:stä. Siinä ovat tietokanta (ei avointa porttia, data nimetyssä volyymissa), sovellus (oletuksena vain `127.0.0.1:8080`) ja varmuuskopiopalvelu.
- Salasana ja muut asetukset luetaan `.env`-tiedostosta, joka ei ole versionhallinnassa. Malli on `.env.example`.
- `make prod` käynnistää kaiken ja odottaa, että palvelut ovat terveitä. Kontit käynnistyvät uudelleen koneen käynnistyessä (`restart: unless-stopped`).

**Varmuuskopiot**

- Varmuuskopiopalvelu ajaa `pg_dump`ia (custom-muoto) käynnistyessään ja sen jälkeen kerran vuorokaudessa kansioon `backups/` ja säilyttää 14 uusinta. Kopio kirjoitetaan ensin väliaikaiseen tiedostoon, jotta keskeytynyt kopio ei näytä valmiilta.
- `make backup` ottaa kopion heti. `make restore FILE=...` pysäyttää sovelluksen, palauttaa kopion yhtenä transaktiona ja käynnistää sovelluksen uudelleen.
- Kopiot ovat tavallisia tiedostoja käyttäjän omistuksessa, joten ne voi siirtää koneen ulkopuolelle omalla varmuuskopiointityökalulla.

**ADR:ien vienti (A-05)**

- `export-adrs` (paketti `tools`) hakee ADR:t REST-rajapinnasta ja kirjoittaa yhden tiedoston jokaista ADR:ää kohden nimellä `NNNN-otsikko.md`, samassa muodossa kuin `docs/adr`-tiedostot. Skriptit eivät importtaa backendia.
- Oletuskansio on `adr-vienti/`, ei `docs/adr/`: sovelluksen ADR-numerot eivät vastaa repon käsin kirjoitettuja ADR:iä, ja yhteinen kansio sotkisi ne. Jos ADR:n otsikko muuttuu, saman numeron vanha tiedosto korvataan. Muihin tiedostoihin ei kosketa.

**Testaus**

- `scripts/prod-smoke.sh` (`make prod-smoke` ja CI:n oma job) buildaa kuvan, käynnistää pinon tyhjästä erillisellä projektinimellä, tallentaa ADR:n, ottaa ja palauttaa kopion ja vie ADR:t.

## Harkitut vaihtoehdot

- **Erillinen nginx tai Caddy frontendille ja välityspalvelimeksi:** tavallinen tuotantomalli, mutta yhdelle käyttäjälle ylimääräinen kontti ja asetustiedosto. Voidaan lisätä eteen myöhemmin, jos tarvitaan TLS tai useampi palvelu.
- **Rajapinta suoraan juuressa ja frontendin polut muutettuna:** vaatisi frontendin muutoksen tai erilaiset polut kehityksessä ja tuotannossa.
- **Varmuuskopiot isäntäkoneen cronilla:** ei ylimääräistä konttia, mutta vaatisi asennuksen koneen asetuksiin ja PostgreSQL-asiakasohjelman isäntään. Compose-palvelu toimii samalla tavalla kaikilla koneilla.
- **Tiedostojärjestelmätason kopio volyymista:** nopea, mutta vaatii tietokannan pysäyttämisen tai yhtenäisen tilannevedoksen. `pg_dump` on yhtenäinen käynnissä olevasta kannasta ja palautettavissa eri PostgreSQL-versioon.
- **Vienti suoraan tietokannasta:** ei tarvitse käynnissä olevaa sovellusta, mutta sitoisi skriptin skeemaan ja rikkoisi moduulirajan.

## Seuraukset

Koko sovellus käynnistyy omalla koneella komennolla `make prod`, ja vaatimuksena on vain Docker. Kopiot ovat samalla koneella, joten ne on siirrettävä muualle, jotta ne suojaavat myös konerikolta. Tämä ratkaisu ei ota kantaa julkaisualustaan: sama kuva soveltuu myöhemmin myös pilveen, mutta varmuuskopiot ja salaisuudet hoidetaan siellä alustan omilla välineillä.
