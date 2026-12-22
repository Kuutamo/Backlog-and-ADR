# ADR-015: ADR:ien haku ja tagit

- **Tila:** Hyväksytty
- **Päivämäärä:** 2026-12-21

## Konteksti

A-04 vaatii, että ADR:iä voi hakea tekstillä, tilalla ja tageilla ja että haku palauttaa osumat otsikosta ja sisällöstä. ADR:illä ei ole vielä tageja. ADR-007:n mukaan ADR:n sisältöä voi muokata vain ehdotusvaiheessa, joten on päätettävä, koskeeko sama rajoitus tageja ja miten tagit tallennetaan.

## Päätös

**Tagit**

- Tageja voi muokata kaikissa tiloissa. Ne ovat luokittelua eivätkä osa päätöstä, joten myös hyväksytyt ja korvatut ADR:t voi luokitella jälkikäteen. Sisällön muokkaus on edelleen sallittu vain ehdotusvaiheessa (ADR-007).
- Tageilla on siksi oma resurssi `PUT /adrs/{number}/tags`, joka korvaa kaikki tagit. `PATCH /adrs/{number}` koskee edelleen vain sisältöä.
- Tagit ovat PostgreSQL:n taulukkosarakkeessa `adrs.tags`. Palvelin tallentaa ne pienillä kirjaimilla, aakkosjärjestyksessä ja ilman toistoja. Tagissa ei voi olla pilkkua, koska käyttöliittymä erottaa tagit sillä.

**Haku**

- `GET /adrs?q=…&status=…&tag=…`. Ehdot yhdistetään. Tilan voi antaa useita kertoja (jokin niistä), samoin tagin (kaikki niistä).
- Jokaisen hakusanan on löydyttävä otsikosta, kontekstista, päätöksestä, vaihtoehdoista tai seurauksista. Vertailu on kirjainkoosta riippumaton osamerkkijonohaku (`ILIKE`).
- Käyttöliittymä näyttää sisällön avattuna, kun haetaan tekstillä, jotta osuman syy näkyy.

## Harkitut vaihtoehdot

- **Tagit omassa taulussa:** mahdollistaisi tagin uudelleennimeämisen yhdessä paikassa ja tagikohtaiset tiedot. Niitä ei tarvita, ja taulukkosarake pitää kyselyt ja mallin yksinkertaisina.
- **PostgreSQL:n kokotekstihaku (`tsvector`):** tuntee sanojen taivutusta ja järjestää osumat, mutta ei löydä sanan osia. Suomen yhdyssanoissa osuma sanan keskeltä on tärkeä, eikä muutaman sadan ADR:n haku tarvitse indeksiä.
- **Haku selaimessa:** käyttöliittymä lataa jo kaikki ADR:t, mutta rajapinnan muut käyttäjät eivät saisi hakua.
- **Tagien lukitseminen hyväksynnässä:** yhtenäinen sisällön kanssa, mutta nykyisiä hyväksyttyjä ADR:iä ei voisi luokitella.

## Seuraukset

Tagin kirjoitusvirhe korjataan jokaisesta ADR:stä erikseen. Haku lukee kaikki rivit, joten jos ADR:iä kertyy tuhansia, tarvitaan indeksi (`pg_trgm`) tai kokotekstihaku. Tagien muutoksista ei jää historiaa. Migraatio 0006 antaa sarakkeelle oletusarvon, joten edellinen sovellusversio toimii uuden skeeman kanssa, jos julkaisu palautetaan (ADR-013).
