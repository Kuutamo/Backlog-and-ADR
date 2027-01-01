# ADR-016: WSJF-pisteytys

- **Tila:** Ehdotettu
- **Päivämäärä:** 2027-01-01

## Konteksti

B-06 vaatii, että tuoteomistaja voi pisteyttää tarinat WSJF:llä (Weighted Shortest Job First): liiketoiminta-arvo, aikakriittisyys, riskin pieneneminen ja työmäärä syötetään, WSJF lasketaan automaattisesti, ja listan voi järjestää WSJF:n mukaan. Päätettävänä on pisteiden asteikko, se tallennetaanko WSJF vai lasketaanko se, ja miten WSJF-järjestys sopii yhteen MoSCoW-prioriteetin (B-04) kanssa.

## Päätös

**Asteikko**

- Kaikki neljä osatekijää annetaan muokatulla Fibonacci-asteikolla **1, 2, 3, 5, 8, 13, 20**. Asteikko on WSJF:n vakiintunut käytäntö (SAFe). Kasvavat välit pakottavat suhteelliseen arvioon eivätkä houkuttele näennäiseen tarkkuuteen.
- Rajapinta hylkää muut arvot (HTTP 422), ja tietokannan CHECK-rajoite pitää saman säännön. Arvo on kokonaisluku, eikä merkkijonoa muunneta luvuksi.
- Osatekijät ovat vapaaehtoisia. Tarinan voi pisteyttää vähitellen, ja `null` tyhjentää yksittäisen pisteen.

**Laskenta**

- WSJF = (liiketoiminta-arvo + aikakriittisyys + riskin pieneneminen) / työmäärä, kahden desimaalin tarkkuudella.
- WSJF lasketaan lukuhetkellä (`StoryRead.wsjf`) eikä sitä tallenneta, joten se ei voi jäädä osatekijöistä jälkeen. Jos jokin osatekijä puuttuu, WSJF on `null`.

**Järjestys**

- `GET /stories?sort=wsjf` järjestää suurimman WSJF:n ensin ja pisteyttämättömät viimeisenä. Tasapelissä uusin on ensin, kuten prioriteettijärjestyksessä.
- Oletus on edelleen prioriteettijärjestys (`sort=priority`, B-04). Suodatus prioriteetilla toimii molemmissa järjestyksissä.
- Käyttöliittymä laskee saman järjestyksen näytettäessä, jotta järjestyksen vaihto ja pisteiden muutos näkyvät heti ilman uutta hakua.

**Yhteensopivuus**

- Uudet sarakkeet ovat vapaaehtoisia, joten edellinen sovellusversio voi yhä tallentaa tarinoita uuden skeeman kanssa, ja automaattinen paluu edelliseen versioon toimii (ADR-013).

## Harkitut vaihtoehdot

- **Vapaa asteikko 1–10:** yksinkertaisempi syöttää, mutta arviot kasautuvat keskelle ja näennäinen tarkkuus (6 vai 7) vie aikaa ilman hyötyä.
- **WSJF tallennettuna sarakkeena:** nopeampi järjestää suurella tarinamäärällä, mutta arvo pitäisi pitää ajan tasalla jokaisessa muutoksessa. Muutaman sadan tarinan järjestäminen lausekkeella on halpaa. Tarvittaessa PostgreSQL:n generoitu sarake antaa saman ilman sovelluskoodia.
- **WSJF korvaa MoSCoW-prioriteetin:** yksi priorisointitapa olisi selkeämpi, mutta MoSCoW on käytössä ja kertoo rajauksen (Won't), jota WSJF ei kerro. Kaksi järjestystä rinnakkain antaa tuoteomistajan valita.

## Seuraukset

Tarinoilla on neljä uutta vapaaehtoista kenttää ja laskettu `wsjf`. Listaa voi katsoa kahdessa järjestyksessä. Jos asteikkoa myöhemmin muutetaan, tarvitaan migraatio, joka muuttaa CHECK-rajoitteet ja olemassa olevat arvot.
