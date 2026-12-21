# ADR-014: Automaattinen julkaisu päähaaran onnistuneesta CI-ajosta

- **Tila:** Hyväksytty
- **Päivämäärä:** 2026-12-21

## Konteksti

ADR-012 linjasi, että julkaisu testiympäristöön käynnistetään aluksi käsin ja automaattinen julkaisu mergestä otetaan käyttöön, kun prosessi on tuttu. Julkaisu ajaa nyt savutestin ja palauttaa epäonnistuessa edellisen version (ADR-013), joten käsin tehty käynnistys ei enää tuo lisää turvaa. D-05 vaatii, että jokainen merge päähaaraan julkaistaan automaattisesti.

Repo on julkinen, ja julkaisulla on laajat oikeudet testiprojektiin. Automaattinen käynnistys ei saa antaa kenenkään ulkopuolisen koodille pääsyä niihin.

## Päätös

1. **Julkaisu käynnistyy päähaaran CI-ajon valmistumisesta** (`workflow_run`). Run workflow -painike jää varalle.
2. **Erillinen job `gate` päättää, julkaistaanko.** Säännöt ovat Python-skriptissä `scripts/src/tools/deploy_gate.py`, ja ne testataan `make check` -komennolla. Automaattisesti julkaistaan vain, kun
   - CI-ajo on push tämän repon päähaaraan. Pelkkä haaran nimi ei riitä, koska forkin PR voi tulla haarasta, jonka nimi on `main`.
   - CI meni läpi.
   - CI:n testaama commit on yhä päähaaran uusin. Vanhan CI-ajon uusinta ei siis korvaa uudempaa versiota.
3. **Julkaistaan täsmälleen CI:n testaama commit.** `workflow_run`-tapahtumassa `GITHUB_SHA` on päähaaran uusin commit, ei CI:n testaama, joten commit tulee aina portilta.
4. **Vain julkaisujobilla on oikeus Google Cloud -tunnukseen** (`id-token: write`). Portilla on vain lukuoikeus repoon.
5. **Julkaisut ajetaan yksi kerrallaan.** Rajoitus on julkaisujobissa, jotta hylätty ajo ei syrjäytä jonottavaa julkaisua.
6. **Myös pelkät dokumenttimuutokset julkaistaan.** Testiympäristön versio on aina sama kuin päähaaran, eikä poikkeuksia tarvitse ylläpitää.

## Harkitut vaihtoehdot

- **Julkaisu `push`-tapahtumasta:** yksinkertaisin, mutta julkaisu alkaisi ennen CI:n valmistumista ja sen pitäisi odottaa CI:tä erikseen.
- **Julkaisujob CI-työnkulun lopussa:** ei tarvitse `workflow_run`-tapahtumaa, mutta CI keskeyttää vanhan ajon uuden tieltä (`cancel-in-progress`), jolloin julkaisu voisi katketa kesken `tofu apply` -vaiheen.
- **Ehdot suoraan työnkulun `if`-lausekkeessa:** ei erillistä jobia, mutta sääntöjä ei voisi testata ajamatta työnkulkua.
- **Hyväksyntä ennen julkaisua (ympäristön *Required reviewers*):** säilyttäisi käsin tehtävän vaiheen. Voidaan ottaa käyttöön GitHubin asetuksista, jos ympäristö muuttuu tuotannoksi.

## Seuraukset

Merge on julkaisupäätös. Se koskee myös Dependabotin PR:iä, infran muutoksia ja migraatioita: `tofu apply` ajetaan ilman, että kukaan katsoo suunnitelmaa välissä, joten muutokset tarkistetaan PR:ssä. D-09 tuo suunnitelman näkyviin PR:ään. Jos kaksi PR:ää mergetään peräkkäin, vain uudempi julkaistaan, ja se sisältää molemmat. Työnkulun muutokset tulevat voimaan vasta päähaarassa, koska `workflow_run` käyttää aina päähaaran työnkulkua.
