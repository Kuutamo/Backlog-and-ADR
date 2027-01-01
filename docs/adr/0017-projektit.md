# ADR-017: Projektit ja projektikohtainen ADR-numerointi

- **Tila:** Ehdotettu
- **Päivämäärä:** 2027-01-01

## Konteksti

Työkalulla halutaan hallita useaa projektia, aluksi Backlog-and-ADR:ää ja JRPG-peliä Utoa. Projektin valinnan jälkeen pitää näkyä vain sen tarinat ja ADR:t, ja myöhemmin myös sen GDD (ADR-018). Nykyisessä mallissa tarinat ja ADR:t ovat yhdessä joukossa, ja ADR-005:n mukaan ADR-numerot juoksevat yhtenä sarjana. Päätettävänä on, miten projekti tunnistetaan, poistetaanko projekteja ja miten ADR:t numeroidaan, kun projekteja on useita.

## Päätös

**Projekti**

- Projektilla on nimi, vapaaehtoinen kuvaus ja yksilöivä **tunniste** (esim. `uto`), joka on osoitteissa ja viitteissä. Tunnisteessa on vain pieniä kirjaimia ja numeroita, ja osat erotetaan yhdellä väliviivalla. Sitä ei voi muuttaa luonnin jälkeen, jotta osoitteet ja viitteet pysyvät voimassa. Nimeä ja kuvausta voi muuttaa.
- Rajapinta: `POST /projects`, `GET /projects`, `GET /projects/{tunniste}`, `PATCH /projects/{tunniste}` ja `PUT /projects/{tunniste}/archive`.
- Migraatio luo projektin **Backlog-and-ADR** (tunniste `backlog-and-adr`, kiinteä id), johon aiemmat tarinat ja ADR:t kuuluvat.

**Arkistointi, ei poistoa**

- Projekteja ei poisteta. Projekti arkistoidaan, ja arkiston voi palauttaa. Sama periaate kuin ADR:issä (ADR-005): päätöshistoria säilyy, eikä tarinoiden tai ADR:ien viitteitä katkea.
- Arkistoitu projekti ei näy oletuslistassa (`?include_archived=true` näyttää sen). Sen sisältö on luettavissa, mutta siihen ei voi lisätä tarinoita eikä ADR:iä (P-02).
- Arkistoinnin ajankohta tallennetaan. Uudelleenarkistointi ei muuta sitä.

**Tarinat ja ADR:t projektin alla (P-02)**

- Jokainen tarina ja ADR kuuluu yhteen projektiin. Polut ovat projektin alla: `/projects/{tunniste}/stories` ja `/projects/{tunniste}/adrs/{numero}`.
- **Jokaisella projektilla on oma ADR-numerosarja** ADR-001:stä alkaen ilman aukkoja. Tämä korvaa ADR-005:n yhteisen sarjan numeroinnin osalta. ADR-005:n muut linjaukset (ADR:iä ei poisteta, numero annetaan palvelimella) pysyvät. Korvaavan ADR:n on oltava samasta projektista.

**Moduulirajat**

- Projektit ovat oma moduulinsa (`api.projects`). Sisältömoduulit (backlog, ADR ja myöhemmin GDD) saavat riippua projekteista, mutta projektit eivät riipu niistä. Backlog- ja ADR-moduulit ovat edelleen toisistaan riippumattomia. import-linter valvoo molemmat säännöt.

## Harkitut vaihtoehdot

- **Yksi yhteinen ADR-sarja kaikille projekteille:** ADR-005 pysyisi ennallaan, mutta Uton ensimmäinen päätös saisi numeron esim. ADR-017. Projektikohtainen sarja vastaa sitä, miten ADR:t toimivat repoissa, ja viennin tiedostot (A-05) sopivat suoraan projektin `docs/adr`-kansioon.
- **Projektin poisto:** yksinkertaisempi siivota, mutta poisto veisi päätöshistorian tai jättäisi orpoja viitteitä. Arkistointi riittää piilottamaan vanhat projektit.
- **Projekti kyselyparametrina (`/stories?project=uto`) polun sijaan:** vanhat polut säilyisivät, mutta ADR:n numero ei enää yksilöi ADR:ää ilman projektia, joten `/adrs/{numero}` olisi monitulkintainen. Polku tekee projektista pakollisen.
- **Muutettava tunniste:** joustava, mutta osoitteet ja viennit rikkoutuisivat. Nimen muutos riittää.

## Seuraukset

Nykyiset polut `/stories` ja `/adrs` siirtyvät projektin alle P-02:ssa, joten käyttöliittymä, ADR:ien vienti ja savutestit päivitetään samalla. ADR-005 merkitään osittain korvatuksi, kun tämä ADR hyväksytään.
