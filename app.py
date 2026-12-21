"""Pigių skrydžių paieška – Streamlit programa.

Duomenys: Travelpayouts (Aviasales) Data API. Kainos imamos iš Aviasales
talpyklos (naudotojų paieškos per pastarąsias 2–7 dienas), todėl prieš
perkant tikslią kainą reikia pasitikrinti paspaudus nuorodą.
"""

from __future__ import annotations

import datetime as dt

import pandas as pd
import requests
import streamlit as st

API = "https://api.travelpayouts.com"
SITE = "https://www.aviasales.com"

ORIGINS = {
    "Vilnius (VNO)": "VNO",
    "Kaunas (KUN)": "KUN",
    "Ryga (RIX)": "RIX",
    "Varšuva (WAW)": "WAW",
}

MONTHS_LT = [
    "", "sausis", "vasaris", "kovas", "balandis", "gegužė", "birželis",
    "liepa", "rugpjūtis", "rugsėjis", "spalis", "lapkritis", "gruodis",
]

st.set_page_config(page_title="Pigūs skrydžiai", page_icon="✈️", layout="wide")


# --------------------------------------------------------------------------
# API
# --------------------------------------------------------------------------
class ApiError(Exception):
    pass


def _get(path: str, params: dict, token: str) -> dict:
    try:
        r = requests.get(
            API + path,
            params=params,
            headers={"X-Access-Token": token, "Accept-Encoding": "gzip"},
            timeout=25,
        )
    except requests.RequestException as e:
        raise ApiError(f"Nepavyko pasiekti API: {e}") from e
    if r.status_code == 401:
        raise ApiError("API raktas neteisingas arba neaktyvus.")
    if r.status_code == 429:
        raise ApiError("Per daug užklausų. Palaukite minutę ir bandykite vėl.")
    if not r.ok:
        raise ApiError(f"API klaida {r.status_code}: {r.text[:200]}")
    js = r.json()
    if isinstance(js, dict) and js.get("success") is False:
        raise ApiError(js.get("error") or "API grąžino klaidą.")
    return js


@st.cache_data(ttl=1800, show_spinner=False)
def fetch_prices(
    token: str,
    origin: str,
    destination: str | None,
    month: str,
    one_way: bool,
    direct: bool,
    currency: str,
    unique: bool,
    market: str | None,
) -> list[dict]:
    """Pigiausi bilietai vienam mėnesiui (/aviasales/v3/prices_for_dates)."""
    params = {
        "origin": origin,
        "departure_at": month,
        "sorting": "price",
        "direct": str(direct).lower(),
        "one_way": str(one_way).lower(),
        "unique": str(unique).lower(),
        "currency": currency,
        "limit": 1000,
        "page": 1,
    }
    if destination:
        params["destination"] = destination
    if market:
        params["market"] = market
    js = _get("/aviasales/v3/prices_for_dates", params, token)
    return js.get("data") or []


@st.cache_data(ttl=7 * 24 * 3600, show_spinner=False)
def load_places() -> tuple[dict, dict]:
    """Miestų/oro uostų kodai -> (pavadinimas, šalis)."""
    places: dict[str, tuple[str, str]] = {}
    countries: dict[str, str] = {}
    try:
        for c in requests.get(f"{API}/data/en/countries.json", timeout=25).json():
            countries[c["code"]] = c.get("name") or c["code"]
        airports_js = requests.get(f"{API}/data/en/airports.json", timeout=25).json()
        cities_js = requests.get(f"{API}/data/en/cities.json", timeout=25).json()
        cities = {}
        for kind, items in (("airports", airports_js), ("cities", cities_js)):  # miestai perrašo oro uostus
            for p in items:
                name = p.get("name") or (p.get("name_translations") or {}).get("en")
                if not name:
                    continue
                country = countries.get(p.get("country_code"), p.get("country_code") or "")
                places[p["code"]] = (name, country)
                if kind == "cities" and p.get("has_flightable_airport", True):
                    cities[f"{name}, {country} ({p['code']})"] = p["code"]
    except (requests.RequestException, ValueError, KeyError):
        return places, {}
    return places, dict(sorted(cities.items()))


# --------------------------------------------------------------------------
# Pagalbinės
# --------------------------------------------------------------------------
def next_months(n: int) -> list[str]:
    today = dt.date.today()
    y, m = today.year, today.month
    out = []
    for _ in range(n):
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m > 12:
            y, m = y + 1, 1
    return out


def month_label(ym: str) -> str:
    y, m = ym.split("-")
    return f"{y} {MONTHS_LT[int(m)]}"


def to_frame(rows: list[dict], places: dict) -> pd.DataFrame:
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows)
    for col in ("return_at", "destination_airport", "airline", "transfers", "return_transfers", "link"):
        if col not in df:
            df[col] = None
    df["isv"] = pd.to_datetime(df["departure_at"], errors="coerce", utc=True).dt.tz_convert(None)
    df["gr"] = pd.to_datetime(df["return_at"], errors="coerce", utc=True).dt.tz_convert(None)
    df["dienos"] = (df["gr"].dt.normalize() - df["isv"].dt.normalize()).dt.days
    df["miestas"] = df["destination"].map(lambda c: places.get(c, (c, ""))[0])
    df["salis"] = df["destination"].map(lambda c: places.get(c, ("", ""))[1])
    df["menuo"] = df["isv"].dt.strftime("%Y-%m")
    df["nuoroda"] = df["link"].map(lambda l: SITE + l if isinstance(l, str) and l.startswith("/") else l)
    df["persedimai"] = df["transfers"].fillna(0).astype(int)
    return df.dropna(subset=["isv", "price"])


def apply_filters(df: pd.DataFrame, one_way: bool, max_price: int, days: tuple[int, int]) -> pd.DataFrame:
    if df.empty:
        return df
    df = df[df["price"] <= max_price]
    if not one_way:
        df = df[df["dienos"].between(days[0], days[1])]
    return df


def show_table(df: pd.DataFrame, currency: str, one_way: bool) -> None:
    cols = {
        "miestas": "Kryptis",
        "salis": "Šalis",
        "price": f"Kaina ({currency.upper()})",
        "isv": "Išvykimas",
    }
    if not one_way:
        cols |= {"gr": "Grįžimas", "dienos": "Dienų"}
    cols |= {"persedimai": "Persėdimai", "airline": "Aviakomp.", "nuoroda": "Patikrinti"}
    view = df[list(cols)].rename(columns=cols)
    st.dataframe(
        view,
        hide_index=True,
        width="stretch",
        column_config={
            "Išvykimas": st.column_config.DatetimeColumn(format="YYYY-MM-DD HH:mm"),
            "Grįžimas": st.column_config.DatetimeColumn(format="YYYY-MM-DD HH:mm"),
            "Patikrinti": st.column_config.LinkColumn(display_text="Aviasales ↗"),
        },
    )


def collect(token, origin, destination, months, one_way, direct, currency, unique, market, places):
    rows, errors = [], []
    bar = st.progress(0.0, text="Ieškau kainų…")
    for i, m in enumerate(months, 1):
        try:
            rows += fetch_prices(token, origin, destination, m, one_way, direct, currency, unique, market)
        except ApiError as e:
            errors.append(f"{month_label(m)}: {e}")
            if "raktas" in str(e):
                break
        bar.progress(i / len(months), text=f"Patikrinta: {month_label(m)}")
    bar.empty()
    for e in dict.fromkeys(errors):
        st.warning(e)
    return to_frame(rows, places)


# --------------------------------------------------------------------------
# UI
# --------------------------------------------------------------------------
st.title("✈️ Pigūs skrydžiai")
st.caption(
    "Kainos iš Aviasales talpyklos (kitų keliautojų paieškos per pastarąsias kelias dienas). "
    "Prieš perkant tikslią kainą patikrinkite paspaudę nuorodą."
)

with st.sidebar:
    st.header("Nustatymai")
    try:
        token = st.secrets.get("TRAVELPAYOUTS_TOKEN", "")
    except Exception:
        token = ""
    if not token:
        token = st.text_input("Travelpayouts API raktas", type="password",
                              help="Geriau įrašykite į .streamlit/secrets.toml")
    origin_label = st.selectbox("Išvykimo oro uostas", list(ORIGINS))
    origin = ORIGINS[origin_label]
    trip = st.radio("Kelionė", ["Į abi puses", "Į vieną pusę"], horizontal=True)
    one_way = trip == "Į vieną pusę"
    days = (1, 60)
    if not one_way:
        days = st.slider("Kelionės trukmė (dienos)", 1, 60, (3, 14))
    direct = st.checkbox("Tik tiesioginiai skrydžiai")
    n_months = st.slider("Kiek mėnesių į priekį", 1, 12, 6)
    max_price = st.number_input("Maksimali kaina", min_value=10, value=500, step=10)
    currency = st.selectbox("Valiuta", ["eur", "usd", "pln"])
    with st.expander("Išplėstiniai"):
        market = st.text_input("Rinka (market)", value="",
                               help="Pvz. lt, pl, de. Tuščia – numatytoji. Skirtingos rinkos turi skirtingą kainų talpyklą.") or None

if not token:
    st.info(
        "Įveskite Travelpayouts API raktą šoninėje juostoje. Jį gausite nemokamai: "
        "užsiregistruokite travelpayouts.com, prisijunkite prie Aviasales programos, "
        "raktą rasite paskyroje (Profile → API token)."
    )
    st.stop()

places, cities = load_places()
months = next_months(n_months)

tab_any, tab_dest = st.tabs(["🌍 Bet kur pigiausiai", "🎯 Konkreti kryptis"])

# ---------------------------- Bet kur ----------------------------
with tab_any:
    st.subheader(f"Pigiausios kryptys iš {origin_label}")
    if st.button("Ieškoti visų krypčių", type="primary", key="any_btn"):
        st.session_state["any_df"] = collect(
            token, origin, None, months, one_way, direct, currency, True, market, places
        )
    df = st.session_state.get("any_df")
    if df is not None:
        df = apply_filters(df, one_way, max_price, days)
        if df.empty:
            st.warning("Pagal filtrus nieko nerasta. Padidinkite kainą, trukmę ar mėnesių skaičių.")
        else:
            best = df.sort_values("price").drop_duplicates("destination")
            c1, c2, c3 = st.columns(3)
            top = best.iloc[0]
            c1.metric("Pigiausia kryptis", f"{top['miestas']}", f"{top['price']:.0f} {currency.upper()}", delta_color="off")
            c2.metric("Rasta krypčių", len(best))
            cheapest_month = df.groupby("menuo")["price"].min().idxmin()
            c3.metric("Pigiausias mėnuo", month_label(cheapest_month))

            countries = sorted(c for c in best["salis"].unique() if c)
            pick = st.multiselect("Filtruoti pagal šalį", countries)
            if pick:
                best = best[best["salis"].isin(pick)]

            st.markdown("**Pigiausia kaina kiekvienai krypčiai**")
            show_table(best.head(200), currency, one_way)

            st.markdown("**Pigiausia rasta kaina pagal mėnesį**")
            by_month = (df.groupby("menuo")["price"].min().rename("Kaina").to_frame())
            by_month.index = [month_label(m) for m in by_month.index]
            st.bar_chart(by_month)

# ------------------------- Konkreti kryptis -------------------------
with tab_dest:
    st.subheader("Kada pigiausia skristi")
    if cities:
        dest_label = st.selectbox("Kryptis", list(cities), index=None, key="dest_sb", placeholder="Pradėkite rašyti miestą…")
        destination = cities.get(dest_label) if dest_label else None
    else:
        destination = st.text_input("Krypties IATA kodas (pvz. BCN, LON)", max_chars=3).upper() or None

    if st.button("Ieškoti datų", type="primary", key="dest_btn", disabled=not destination):
        st.session_state["dest_df"] = collect(
            token, origin, destination, months, one_way, direct, currency, False, market, places
        )
        st.session_state["dest_code"] = destination
    df = st.session_state.get("dest_df")
    if df is not None and st.session_state.get("dest_code") == destination:
        df = apply_filters(df, one_way, max_price, days)
        if df.empty:
            st.warning("Šia kryptimi pagal filtrus kainų nerasta. Kai kurioms kryptims talpykloje "
                       "duomenų mažai – pabandykite be 'tik tiesioginiai' ar kitą rinką.")
        else:
            df = df.sort_values("price")
            top = df.iloc[0]
            c1, c2, c3 = st.columns(3)
            c1.metric("Pigiausia kaina", f"{top['price']:.0f} {currency.upper()}")
            c2.metric("Data", top["isv"].strftime("%Y-%m-%d"))
            month_min = df.groupby("menuo")["price"].min()
            c3.metric("Pigiausias mėnuo", month_label(month_min.idxmin()))

            st.markdown("**Pigiausia kaina kiekvieną dieną**")
            daily = df.groupby(df["isv"].dt.normalize())["price"].min().rename("Kaina")
            st.line_chart(daily)

            st.markdown("**Pagal mėnesį**")
            mm = df.groupby("menuo")["price"].agg(["min", "median", "count"])
            mm.columns = ["Pigiausia", "Mediana", "Variantų"]
            mm.index = [month_label(m) for m in mm.index]
            st.dataframe(mm, width="stretch")

            st.markdown("**20 pigiausių variantų**")
            show_table(df.drop_duplicates(["isv", "gr", "price"]).head(20), currency, one_way)
