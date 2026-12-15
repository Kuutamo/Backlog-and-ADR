# ADR-010: Testien pakotus Clauden työssä

- **Tila:** Hyväksytty
- **Päivämäärä:** 2026-12-15

## Konteksti

Suurin osa koodista kirjoitetaan Clauden kanssa. CLAUDE.md:n ohje "aja `make check` ennen PR:ää" on pelkkä ohje: se voi unohtua, ja ympäristörajoitus (esim. puuttuva Docker) on helppo tulkita luvaksi jättää testit ajamatta. Lisäksi epäonnistuvan testin voi "korjata" heikentämällä testiä (ohitus, poisto, löysempi odotusarvo, vaimennuskommentti), jolloin CI on vihreä, vaikka vika on yhä koodissa.

## Päätös

**Testit ajetaan aina (Stop-hook)**

- Repon `.claude/settings.json` määrittelee Claude Coden Stop-hookin, joka ajaa skriptin `scripts/src/tools/check_guard.py` aina, kun Claude yrittää lopettaa vuoronsa.
- Jos työpuussa on muutoksia tai haarassa on committeja, joita `origin/main`:ssa ei ole, hook ajaa `make check` -komennon (samat tarkistukset kuin CI). Jos tarkistukset epäonnistuvat, lopettaminen estetään ja Claude saa tulosteen loppuosan korjattavaksi.
- Vihreän ajon tila tallennetaan `.git/claude-check-guard.json`-tiedostoon, joten pelkkiin kysymyksiin vastaaminen ei aja tarkistuksia uudelleen, jos koodi ei ole muuttunut.
- Jos Docker ei ole käytettävissä, backendin tietokantatestit eivät voi ajautua. Hook käsittelee tämän epäonnistumisena: Claude ohjataan käynnistämään Docker tai kertomaan käyttäjälle, että testit jäivät ajamatta.
- Loputtoman silmukan estämiseksi lopettaminen estetään enintään kolme kertaa peräkkäin. Sen jälkeen Claude pääsee kertomaan tilanteesta, ja käyttäjälle näytetään varoitus, ettei työ ole valmis.

**Heikentämisen tunnistus**

- Hook etsii muutoksista (verrattuna `origin/main`:iin) merkkejä testien heikentämisestä: lisätyt ohitukset (`skip`, `xfail`, `.only`, `.todo`), poistetut testitiedostot, testifunktiot ja tarkistukset (`assert`, `expect`), vaimennuskommentit (`type: ignore`, `noqa`, `eslint-disable`, `@ts-ignore`) sekä löysennetyt testiasetukset.
- Jokainen uusi löydös näytetään käyttäjälle, ja Claude pysäytetään kerran perustelemaan se. Hook ei voi päätellä, onko muutos oikeutettu, joten lopullinen tarkistus jää PR-katselmointiin.

**Kielto ohjeena**

- CLAUDE.md kieltää testien heikentämisen ja edellyttää, että testiä muutetaan vain käyttäjän luvalla.

## Harkitut vaihtoehdot

- **Pelkkä ohje CLAUDE.md:ssä:** kevyin, mutta riippuu siitä, noudattaako Claude ohjetta.
- **PreToolUse-hook, joka estää testitiedostojen muokkauksen:** estäisi myös uusien testien kirjoittamisen, mikä on ristiriidassa "ensin testit" -periaatteen kanssa.
- **Pelkkä CI:** tarkistaa vasta PR:ssä, eikä tunnista heikennettyjä testejä.

## Seuraukset

- Muutoksia sisältävä vuoro kestää vähintään `make check` -ajon verran (noin minuutteja), ja ympäristössä on oltava riippuvuudet asennettuna (`make install`) ja Docker käynnissä.
- Tunnistus on heuristinen: se voi antaa vääriä hälytyksiä (esim. testin siirto toiseen tiedostoon) ja ohittaa hienovaraisen heikennyksen. Väärä hälytys maksaa yhden perustelun, ja katselmointi on edelleen viimeinen varmistus.
- Hook koskee vain Claude Codea. Ihmisen tekemät muutokset tarkistaa CI.
