# ADR-007: Tarinoiden ja ADR:ien tilat ja muokattavuus

- **Tila:** Hyväksytty (2027-01-01)
- **Päivämäärä:** 2026-12-01

## Konteksti

B-02 vaatii tarinan muokkauksen ja poiston, B-05 tarinan tilan (Backlog, Työn alla, Valmis) ja A-02 ADR:n tilan vaihdon (Ehdotettu, Hyväksytty, Hylätty, Korvattu) niin, että tilamuutos ja sen päivämäärä tallentuvat. Tarvitaan päätös siitä, miten tilat tallennetaan, mitkä tilasiirtymät sallitaan ja saako ADR:n sisältöä muuttaa jälkikäteen. ADR-005 linjasi jo, että ADR:iä ei poisteta vaan niiden tila muutetaan.

## Päätös

**Tallennus**

- Tila on merkkijonosarake, jonka arvot ovat englanninkielisiä koodeja (`backlog`, `in_progress`, `done`; `proposed`, `accepted`, `rejected`, `superseded`). Tarkistusrajoite (CHECK) pitää arvot sallituissa. Suomenkieliset nimet ovat vain käyttöliittymässä.
- ADR:lle tallennetaan nykyinen tila ja sen vaihtohetki (`status_changed_at`). Luonti on ensimmäinen tilamuutos, joten uuden ADR:n vaihtohetki on sama kuin luontihetki.
- Korvatulle ADR:lle tallennetaan korvaavan ADR:n numero (`superseded_by`, viiteavain numeroon). Tietokantarajoite varmistaa, että numero on annettu silloin ja vain silloin, kun tila on Korvattu.

**Tarinat**

- Tilan voi vaihtaa mihin tahansa toiseen tilaan, koska kanban-taululla tarina voi myös palata taaksepäin.
- Tarinan voi poistaa pysyvästi. Käyttöliittymä kysyy vahvistuksen ennen poistoa.

**ADR:ien elinkaari**

- Sallitut siirtymät: Ehdotettu → Hyväksytty tai Hylätty, ja Hyväksytty → Korvattu. Hylätty ja Korvattu ovat lopullisia tiloja. Kielletty siirtymä palauttaa HTTP 409:n.
- Korvaavan ADR:n on oltava toinen, jo hyväksytty ADR.
- Sisältöä voi muokata vain tilassa Ehdotettu. Hyväksytty päätös muuttuu vain korvaamalla se uudella ADR:llä, jolloin alkuperäinen perustelu säilyy.
- Säännöt ovat yhdessä paikassa (`api.adr.lifecycle`), ja tilan vaihto ja muokkaus lukitsevat rivin (`SELECT … FOR UPDATE`), jotta rinnakkaiset pyynnöt eivät ohita sääntöjä.

**Rajapinta**

- `PATCH /stories/{id}` ja `DELETE /stories/{id}`.
- `PATCH /adrs/{number}` sisällölle ja erillinen `PUT /adrs/{number}/status` tilalle. Erillinen tilaresurssi pitää elinkaaren säännöt erillään sisällön muokkauksesta.

## Harkitut vaihtoehdot

- **PostgreSQL:n oma enum-tyyppi:** tiukka, mutta arvon lisääminen ja poistaminen vaatii erityisiä migraatioita. Merkkijono ja CHECK-rajoite antavat saman suojan, ja niitä on helpompi muuttaa.
- **Tilahistoria omaan tauluun:** näyttäisi koko historian, mutta A-02 vaatii vain tilamuutoksen ja sen päivämäärän. Historia voidaan lisätä myöhemmin ilman, että nykyinen malli muuttuu.
- **ADR:n vapaa muokkaus kaikissa tiloissa:** yksinkertaisempi, mutta hyväksytyn päätöksen perustelut voisivat muuttua huomaamatta, mikä on vastoin ADR-käytäntöä.
- **Vapaat tilasiirtymät myös ADR:ille:** joustava, mutta esimerkiksi hylätyn päätöksen palauttaminen hyväksytyksi hämärtäisi päätöshistorian. Uusi ehdotus on selkeämpi tapa.

## Seuraukset

Virheellisesti hyväksytyn ADR:n korjaaminen vaatii uuden ADR:n, joka korvaa sen. Tarinan poisto on pysyvä, eikä sitä voi perua. Olemassa olevat ADR:t saavat migraatiossa tilan Ehdotettu, ja niiden vaihtohetkeksi tulee luontihetki.
