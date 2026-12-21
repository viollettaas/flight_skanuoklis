# ✈️ Pigūs skrydžiai

Streamlit programa pigiausiems skrydžiams rasti. Sąsaja sukurta pagal Google Flights, Skyscanner ir Kiwi principus.

**Paieška**
- **Iš kur**: iki 3 oro uostų vienu metu (Vilnius, Kaunas, Ryga, Varšuva, Talinas).
- **Į kur**: „🌍 Bet kur“ arba bet kuris miestas. Pasirinkus miestą programa pati persijungia į krypties vaizdą.
- **Regionai** (vienu paspaudimu): Europa, Artimieji Rytai, Vidurinė Azija (su Kaukazu), Azija, Afrika, Šiaurės Amerika, Pietų Amerika, Okeanija.
- **Laikotarpis**: datos nuo–iki arba greiti mygtukai (Šį mėnesį, Kitą mėnesį, 3 mėn., 6 mėn., Vasarą, Visus metus) ir kelionės trukmė dienomis.
- Rezultatai atsinaujina **patys**, mygtuko „Ieškoti“ nereikia.

**Rezultatai**
- Filtrų juosta virš rezultatų: persėdimai, kaina, aviakompanijos, išvykimo dienos, skrydžio trukmė, „🔥 Puikios kainos“, „✕ Išvalyti“.
- Rikiavimas: 💰 Pigiausi / ⭐ Geriausi / ⚡ Greičiausi, su kaina ant kiekvieno skirtuko.
- **Nuolaida nuo įprastos kainos**: 🔥 Puiki kaina (≥ 20 % pigiau nei įprastai šia kryptimi) ir 👍 Gera kaina (≥ 10 %), rodoma, kiek sutaupote.
- **Kainų žemėlapis** (kaip Ryanair / Skyscanner): kiekviena kryptis su kaina, spalva pagal nuolaidą. Paspaudus tašką – pasiūlymo kortelė ir orai tuo metu.
- Krypties vaizde: kainų lygio juosta (žemos / įprastos / aukštos), kainų kalendorius, pigiausias mėnuo, geriausios datos.
- **Orai kelionės metu** (Open-Meteo, nemokamai, be rakto): temperatūra, lietingos dienos, saulė.
- **Tikra kaina dabar** (Ignav, 1 000 nemokamų užklausų, nebūtina): vienu paspaudimu patikrina 3 pigiausias datas.

## Duomenys

Duomenys gaunami iš [Travelpayouts / Aviasales Data API](https://support.travelpayouts.com/hc/en-us/articles/203956163). Tai nemokamas API. Kainos jame yra iš talpyklos, sukauptos per pastarąsias 2–7 dienas. Tai puikiai tinka ieškant, *kur ir kada* pigu, bet prieš perkant tikslią kainą reikia patikrinti nuoroda „Aviasales ↗“.

## API raktas

1. Užsiregistruokite [travelpayouts.com](https://www.travelpayouts.com).
2. Prisijunkite prie **Aviasales** programos.
3. Raktą rasite paskyroje: **Profile → API token**.

## Papildomas raktas (nebūtina)

Tikroms kainoms tikrinti: užsiregistruokite [ignav.com](https://ignav.com) (1 000 nemokamų užklausų, kortelės nereikia) ir įrašykite į Secrets:

```toml
IGNAV_API_KEY = "jūsų_ignav_raktas"
```

Be šio rakto visa kita veikia.

## Paleidimas kompiuteryje

```bash
pip install -r requirements.txt
mkdir -p .streamlit
echo 'TRAVELPAYOUTS_TOKEN = "jūsų_raktas"' > .streamlit/secrets.toml
streamlit run app.py
```

## Streamlit Community Cloud

Įkelkite į GitHub. Aplikacijos nustatymuose **Settings → Secrets** įrašykite:

```toml
TRAVELPAYOUTS_TOKEN = "jūsų_raktas"
```

Nekelkite `secrets.toml` į GitHub (failas įtrauktas į `.gitignore`).

## Patarimai

- Jei kurios nors krypties kainų mažai, išplėstiniuose nustatymuose pabandykite kitą rinką (`market`, pvz. `lt` arba `pl`).
- Užklausų rezultatai talpinami 30 min. Filtrai, regionai ir rikiavimas veikia akimirksniu, be naujų užklausų.
- „Įprasta kaina“ – visų tai krypčiai rastų variantų mediana. Ji skaičiuojama, kai variantų yra bent 3.
- Failas `.streamlit/config.toml` nustato šviesią temą ir įjungia `static/` aplanką. Žemėlapio kontūrai (`static/topojson/`) pateikiami kartu su programa, todėl įkelkite visus failus.
