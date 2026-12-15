# Ohjeet Claudelle

- Projektin kieli on suomi: dokumentaatio, ADR:t, commit-viestien kuvaukset ja käyttöliittymätekstit. Koodin nimet englanniksi.
- Backlog ja päätökset ovat Notionissa. Tarkista tarinan hyväksymiskriteerit sieltä ennen toteutusta.
- Työskentelytapa: README:n kohta "Työskentelytapa". Kerro suunnitelma ja odota hyväksyntä ennen muutoksia.
- Ensin testit, sitten toteutus. Aja `make check` ennen PR:ää.
- Testit ajetaan aina. Repon Stop-hook (`.claude/settings.json`) ajaa `make check` -komennon ennen kuin vuoron voi lopettaa, jos muutoksia on ([ADR-010](docs/adr/0010-testien-pakotus.md)). Jos Docker ei ole käytettävissä, käynnistä se. Jos se ei onnistu, kerro käyttäjälle, mitkä testit jäivät ajamatta. Älä koskaan väitä testien menneen läpi, jos niitä ei ajettu.
- Testejä ei koskaan heikennetä, jotta ne menisivät läpi: älä poista, ohita (`skip`, `xfail`, `.only`), löysennä tai vaimenna testejä tai tarkistuksia (`type: ignore`, `noqa`, `eslint-disable`), äläkä muuta odotettua arvoa vastaamaan virheellistä toteutusta. Korjaa vika koodissa. Jos testi on mielestäsi väärä tai muutos on muuten tarpeen, kysy käyttäjältä ensin ja perustele.
- Python: mypy strict, ruff, rivinpituus 100. Backlog- ja ADR-moduulit eivät saa importata toisiaan.
- Merkittävä tekninen valinta kirjataan uutena ADR:nä kansioon `docs/adr/` (muoto `NNNN-otsikko.md`).
