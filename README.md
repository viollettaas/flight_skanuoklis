# ✈️ Pigūs skrydžiai

Streamlit programa, kuri ieško pigiausių skrydžių iš Vilniaus (ir Kauno, Rygos, Varšuvos):

- **Bet kur pigiausiai**: visos kryptys iš pasirinkto oro uosto per artimiausius 1–12 mėnesių, kiekvienai krypčiai rodoma pigiausia kaina, galima filtruoti pagal šalį.
- **Konkreti kryptis**: pigiausia kaina kiekvieną dieną (grafikas), mėnesių suvestinė ir 20 pigiausių variantų.

Filtrai: į vieną ar abi puses, kelionės trukmė dienomis, tik tiesioginiai, maksimali kaina, valiuta.

## Duomenys

Duomenys gaunami iš [Travelpayouts / Aviasales Data API](https://support.travelpayouts.com/hc/en-us/articles/203956163). Tai nemokamas API. Kainos jame yra iš talpyklos, sukauptos per pastarąsias 2–7 dienas. Tai puikiai tinka ieškant, *kur ir kada* pigu, bet prieš perkant tikslią kainą reikia patikrinti nuoroda „Aviasales ↗“.

## API raktas

1. Užsiregistruokite [travelpayouts.com](https://www.travelpayouts.com).
2. Prisijunkite prie **Aviasales** programos.
3. Raktą rasite paskyroje: **Profile → API token**.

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
- Užklausų rezultatai talpinami 30 min, todėl filtrus galima keisti be naujų užklausų.
