"""Pigūs skrydžiai – Streamlit programa.

Duomenys: Travelpayouts (Aviasales) Data API. Kainos imamos iš Aviasales
talpyklos (naudotojų paieškos per pastarąsias 2–7 dienas), todėl prieš
perkant tikslią kainą reikia pasitikrinti paspaudus nuorodą.
"""

from __future__ import annotations

import datetime as dt
import html

import altair as alt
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

MONTHS_LT = ["", "sausis", "vasaris", "kovas", "balandis", "gegužė", "birželis",
             "liepa", "rugpjūtis", "rugsėjis", "spalis", "lapkritis", "gruodis"]
MONTHS_SHORT = ["", "sau", "vas", "kov", "bal", "geg", "bir",
                "lie", "rgp", "rgs", "spa", "lap", "grd"]

# Šalių kodai (ISO 3166-1 alpha-2) pagal regionus. Kipras ir Turkija priskirti Europai.
REGION_CODES = {
    "Europa": "AD AL AT AX BA BE BG BY CH CY CZ DE DK EE ES FI FO FR GB GG GI GR HR HU IE IM IS IT "
              "JE LI LT LU LV MC MD ME MK MT NL NO PL PT RO RS RU SE SI SJ SK SM TR UA XK",
    "Azija": "AE AF AM AZ BD BH BN BT CC CN CX GE HK ID IL IN IO IQ IR JO JP KG KH KP KR KW KZ LA "
             "LB LK MM MN MO MV MY NP OM PH PK PS QA SA SG SY TH TJ TM TW UZ VN YE",
    "Šiaurės Amerika": "AG AI AW BB BL BM BQ BS BZ CA CR CU CW DM DO GD GL GP GT HN HT JM KN KY LC "
                       "MF MQ MS MX NI PA PM PR SV TC TT US VC VG VI",
    "Pietų Amerika": "AR BO BR CL CO EC FK GF GS GY PE PY SR UY VE",
    "Afrika": "AO BF BI BJ BW CD CF CG CI CM CV DJ DZ EG ER ET GA GH GM GN GQ GW KE KM LR LS LY MA "
              "MG ML MR MU MW MZ NA NE NG RE RW SC SD SH SL SN SO SS ST SZ TD TG TN TZ UG YT ZA ZM ZW",
    "Okeanija": "AS AU CK FJ FM GU KI MH MP NC NF NR NU NZ PF PG PW SB TK TO TV VU WF WS",
}
REGION_OF = {cc: reg for reg, codes in REGION_CODES.items() for cc in codes.split()}
REGIONS = list(REGION_CODES)
REGION_ICON = {"Europa": "🏰", "Azija": "🏯", "Šiaurės Amerika": "🗽",
               "Pietų Amerika": "🌴", "Afrika": "🦁", "Okeanija": "🏝️"}

VIEW_ANY = "🌍  Bet kur pigiausiai"
VIEW_DEST = "🎯  Konkreti kryptis"

st.set_page_config(page_title="Pigūs skrydžiai", page_icon="✈️", layout="wide",
                   initial_sidebar_state="expanded")

# ============================================================
# CSS (stilius kaip Rinkos pulse)
# ============================================================
CSS = """
<style>
.stApp { background: #ffffff; }
.block-container { padding-top: 1.2rem; padding-left: 2rem; padding-right: 2rem; max-width: 100% !important; }

section[data-testid="stSidebar"] {
    background: radial-gradient(circle at top left, #0c356b 0%, #061d3a 35%, #03162d 100%) !important;
    min-width: 350px !important; max-width: 350px !important;
}
section[data-testid="stSidebar"][aria-expanded="false"] { min-width: 0 !important; max-width: 0 !important; }

/* Tekstas tamsiame soniniame meniu */
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] *,
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] *,
section[data-testid="stSidebar"] [role="radiogroup"] label *,
section[data-testid="stSidebar"] [data-testid="stCheckbox"] label *,
section[data-testid="stSidebar"] [data-testid="stSliderThumbValue"],
section[data-testid="stSidebar"] [data-testid="stSliderTickBarMin"],
section[data-testid="stSidebar"] [data-testid="stSliderTickBarMax"],
section[data-testid="stSidebar"] [data-testid="stExpander"] summary * { color: #ffffff !important; }
section[data-testid="stSidebar"] [data-testid="stExpander"] details {
    background: rgba(255,255,255,0.04); border: 1px solid rgba(157,190,230,0.22); border-radius: 12px;
}

/* Laukeliai – balti su tamsiu tekstu */
section[data-testid="stSidebar"] div[data-baseweb="select"] > div,
section[data-testid="stSidebar"] div[data-baseweb="input"] {
    background: #ffffff !important; border: 1px solid #cbd5e1 !important; border-radius: 12px !important;
}
section[data-testid="stSidebar"] div[data-baseweb="select"] *,
section[data-testid="stSidebar"] div[data-baseweb="input"] input {
    color: #061b34 !important; -webkit-text-fill-color: #061b34 !important;
}
section[data-testid="stSidebar"] [data-testid="stNumberInput"] button { background: #e3efff !important; color: #061b34 !important; }

/* Kortelės soniniame meniu */
section[data-testid="stSidebar"] div[class*="st-key-card_"] {
    background: rgba(255,255,255,0.055); border: 1px solid rgba(157,190,230,0.28) !important;
    border-radius: 17px; padding: 16px 14px 6px 14px; box-shadow: 0 18px 45px rgba(0,0,0,0.24);
    margin-bottom: 6px;
}
.sidebar-card-title { font-size: 16px; font-weight: 900; color: #fff; margin-bottom: 2px; }

.brand { display: flex; align-items: center; gap: 12px; font-size: 25px; font-weight: 950; color: #fff; margin: 0 0 6px 0; }
.brand-icon { width: 38px; height: 38px; border-radius: 11px; background: rgba(255,255,255,0.16);
    display: flex; align-items: center; justify-content: center; font-size: 21px; }

/* Navigacija (radio kaip kortelės) */
.st-key-view div[role="radiogroup"] { flex-direction: column; gap: 10px; }
.st-key-view div[role="radiogroup"] > label {
    min-height: 56px; width: 100%; margin: 0; padding: 0 18px; border-radius: 16px;
    background: rgba(255,255,255,0.055); border: 1px solid rgba(157,190,230,0.26); align-items: center;
}
.st-key-view div[role="radiogroup"] > label:has(input:checked) {
    background: rgba(20,120,255,0.14); border: 3px solid #68bdff;
}
.st-key-view div[role="radiogroup"] > label > div:first-child { display: none; }
.st-key-view div[role="radiogroup"] > label p { font-weight: 900 !important; font-size: 16px !important; }

/* Regionų mygtukai */
.st-key-regions button {
    background: rgba(255,255,255,0.07) !important; border: 1px solid rgba(157,190,230,0.35) !important;
    color: #ffffff !important; border-radius: 999px !important; font-weight: 800 !important;
}
.st-key-regions button * { color: #ffffff !important; }
.st-key-regions button[kind="pillsActive"] {
    background: linear-gradient(135deg, #1478ff, #0066ff) !important; border-color: #68bdff !important;
}

section[data-testid="stSidebar"] .stButton > button {
    background: linear-gradient(135deg, #1478ff, #0066ff) !important; color: white !important;
    border: none !important; border-radius: 12px !important; height: 52px !important;
    font-weight: 900 !important; font-size: 16px !important;
}
section[data-testid="stSidebar"] .stButton > button * { color: white !important; }

/* Pagrindinė dalis */
.hero-card {
    background: linear-gradient(135deg, #ffffff 0%, #f2f8ff 52%, #dcecff 100%);
    border: 1px solid #dbe7f5; border-radius: 18px; padding: 28px 32px;
    box-shadow: 0 8px 28px rgba(8,44,84,0.08); margin-bottom: 18px;
}
.hero-inner { display: flex; align-items: flex-start; gap: 18px; }
.hero-icon { width: 58px; height: 58px; border-radius: 14px; background: #e3efff;
    display: flex; align-items: center; justify-content: center; font-size: 30px; flex-shrink: 0; }
.hero-title { font-size: 36px; line-height: 1.05; font-weight: 950; color: #071f3d; margin: 0; padding: 0; }
.hero-text { color: #34435a; margin-top: 8px; font-size: 15px; max-width: 820px; }
.hero-chips { margin-top: 12px; display: flex; flex-wrap: wrap; gap: 8px; }
.hero-chip { background: #ffffff; border: 1px solid #c9dff8; color: #0b3f77; border-radius: 999px;
    padding: 4px 12px; font-size: 13px; font-weight: 800; }

.info-box { background: #eaf3ff; color: #0b3f77; border: 1px solid #c9dff8; border-radius: 14px;
    padding: 18px 20px; margin-top: 8px; font-weight: 700; }
.warn-box { background: #fff7e6; color: #7a4b00; border: 1px solid #ffe1a8; border-radius: 14px;
    padding: 14px 18px; margin: 8px 0; font-weight: 700; }

.section-title { font-size: 21px; font-weight: 950; color: #071f3d; margin: 26px 0 12px 0; }

.kpi-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 14px; }
.kpi-card { background: #fff; border: 1px solid #dbe7f5; border-radius: 16px; padding: 16px 18px;
    box-shadow: 0 10px 28px rgba(8,44,84,0.06); }
.kpi-label { color: #5b6b82; font-size: 13px; font-weight: 800; text-transform: uppercase; letter-spacing: .03em; }
.kpi-value { color: #071f3d; font-size: 26px; font-weight: 950; margin-top: 4px; line-height: 1.15; }
.kpi-sub { color: #1478ff; font-size: 14px; font-weight: 800; margin-top: 2px; }

.region-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 12px; }
.region-card { background: linear-gradient(160deg, #061d3a, #0c356b); color: #fff; border-radius: 16px;
    padding: 14px 16px; box-shadow: 0 10px 28px rgba(8,44,84,0.15); }
.region-name { font-weight: 900; font-size: 15px; color: #fff; }
.region-price { font-size: 24px; font-weight: 950; margin-top: 6px; color: #fff; }
.region-price span { font-size: 13px; color: #b8c9df; font-weight: 700; }
.region-sub { color: #b8c9df; font-size: 12px; margin-top: 2px; }

.deal-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: 14px; }
a.deal-card { display: block; text-decoration: none !important; background: #fff; border: 1px solid #dbe7f5;
    border-radius: 18px; padding: 16px 18px; box-shadow: 0 10px 28px rgba(8,44,84,0.07);
    transition: transform .12s ease, box-shadow .12s ease, border-color .12s ease; }
a.deal-card:hover { transform: translateY(-3px); box-shadow: 0 16px 34px rgba(8,44,84,0.14); border-color: #68bdff; }
.deal-top { display: flex; align-items: center; gap: 12px; }
.deal-flag { font-size: 30px; line-height: 1; }
.deal-city { color: #071f3d; font-size: 18px; font-weight: 950; line-height: 1.1; }
.deal-country { color: #5b6b82; font-size: 13px; font-weight: 700; }
.deal-price { color: #0066ff; font-size: 32px; font-weight: 950; margin-top: 12px; line-height: 1; }
.deal-price span { font-size: 15px; color: #5b6b82; font-weight: 800; }
.deal-dates { color: #34435a; font-size: 14px; font-weight: 700; margin-top: 10px; }
.deal-tags { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }
.tag { background: #eef4fb; color: #34435a; border-radius: 999px; padding: 3px 10px; font-size: 12px; font-weight: 800; }
.tag-direct { background: #e3fbf1; color: #067a4f; }
.tag-cta { background: #061b34; color: #fff; margin-left: auto; }

[data-testid="stDataFrame"] { border: 1px solid #dbe7f5; border-radius: 14px; overflow: hidden;
    box-shadow: 0 10px 28px rgba(8,44,84,0.06); }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ============================================================
# API
# ============================================================
class ApiError(Exception):
    pass


def _get(path: str, params: dict, token: str) -> dict:
    try:
        r = requests.get(API + path, params=params,
                         headers={"X-Access-Token": token, "Accept-Encoding": "gzip"}, timeout=25)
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
def fetch_prices(token, origin, destination, month, one_way, direct, currency, unique, market) -> list[dict]:
    """Pigiausi bilietai vienam mėnesiui (/aviasales/v3/prices_for_dates)."""
    params = {
        "origin": origin, "departure_at": month, "sorting": "price",
        "direct": str(direct).lower(), "one_way": str(one_way).lower(), "unique": str(unique).lower(),
        "currency": currency, "limit": 1000, "page": 1,
    }
    if destination:
        params["destination"] = destination
    if market:
        params["market"] = market
    return _get("/aviasales/v3/prices_for_dates", params, token).get("data") or []


@st.cache_data(ttl=7 * 24 * 3600, show_spinner=False)
def load_places() -> tuple[dict, list]:
    """Kodas -> (pavadinimas, šalis, šalies kodas); miestų sąrašas krypties pasirinkimui."""
    places: dict[str, tuple[str, str, str]] = {}
    cities: list[tuple[str, str, str]] = []
    try:
        countries = {c["code"]: c.get("name") or c["code"]
                     for c in requests.get(f"{API}/data/en/countries.json", timeout=25).json()}
        airports_js = requests.get(f"{API}/data/en/airports.json", timeout=25).json()
        cities_js = requests.get(f"{API}/data/en/cities.json", timeout=25).json()
    except (requests.RequestException, ValueError, KeyError):
        return places, cities
    for kind, items in (("airports", airports_js), ("cities", cities_js)):  # miestai perrašo oro uostus
        for p in items:
            name = p.get("name") or (p.get("name_translations") or {}).get("en")
            if not name or not p.get("code"):
                continue
            cc = p.get("country_code") or ""
            places[p["code"]] = (name, countries.get(cc, cc), cc)
            if kind == "cities" and p.get("has_flightable_airport", True):
                cities.append((f"{name}, {countries.get(cc, cc)} ({p['code']})", p["code"], REGION_OF.get(cc, "")))
    cities.sort()
    return places, cities


# ============================================================
# Pagalbinės
# ============================================================
def esc(x) -> str:
    return html.escape("" if x is None or (isinstance(x, float) and pd.isna(x)) else str(x))


def flag(cc: str) -> str:
    if isinstance(cc, str) and len(cc) == 2 and cc.isalpha():
        return "".join(chr(0x1F1E6 + ord(c) - 65) for c in cc.upper())
    return "🌍"


def next_months(n: int) -> list[str]:
    today = dt.date.today()
    y, m, out = today.year, today.month, []
    for _ in range(n):
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m > 12:
            y, m = y + 1, 1
    return out


def month_label(ym: str) -> str:
    y, m = ym.split("-")
    return f"{y} {MONTHS_LT[int(m)]}"


def short_date(ts) -> str:
    return f"{ts.day} {MONTHS_SHORT[ts.month]}" if pd.notna(ts) else ""


def money(v, cur) -> str:
    return f"{v:,.0f}".replace(",", " ") + f" {cur.upper()}"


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
    meta = df["destination"].map(lambda c: places.get(c, (c, "", "")))
    df["miestas"] = meta.str[0]
    df["salis"] = meta.str[1]
    df["cc"] = meta.str[2]
    df["regionas"] = df["cc"].map(lambda c: REGION_OF.get(c, "Kita"))
    df["menuo"] = df["isv"].dt.strftime("%Y-%m")
    df["nuoroda"] = df["link"].map(lambda l: SITE + l if isinstance(l, str) and l.startswith("/") else l)
    df["persedimai"] = pd.to_numeric(df["transfers"], errors="coerce").fillna(0).astype(int)
    return df.dropna(subset=["isv", "price"])


def apply_filters(df, one_way, max_price, days, regions) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame()
    df = df[df["price"] <= max_price]
    if not one_way:
        df = df[df["dienos"].between(days[0], days[1])]
    if regions:
        df = df[df["regionas"].isin(regions)]
    return df


def collect(token, origin, destination, months, one_way, direct, currency, unique, market, places):
    rows, errors = [], []
    bar = st.progress(0.0, text="Ieškau kainų…")
    for i, m in enumerate(months, 1):
        try:
            rows += fetch_prices(token, origin, destination, m, one_way, direct, currency, unique, market)
        except ApiError as e:
            errors.append(str(e))
            if "raktas" in str(e):
                break
        bar.progress(i / len(months), text=f"Patikrinta: {month_label(m)}")
    bar.empty()
    return to_frame(rows, places), list(dict.fromkeys(errors))


# ============================================================
# HTML komponentai
# ============================================================
def hero(icon, title, text, chips=()):
    chips_html = "".join(f'<span class="hero-chip">{esc(c)}</span>' for c in chips)
    st.markdown(
        f'<div class="hero-card"><div class="hero-inner"><div class="hero-icon">{icon}</div><div>'
        f'<h1 class="hero-title">{esc(title)}</h1><div class="hero-text">{esc(text)}</div>'
        f'<div class="hero-chips">{chips_html}</div></div></div></div>',
        unsafe_allow_html=True,
    )


def section(title):
    st.markdown(f'<div class="section-title">{esc(title)}</div>', unsafe_allow_html=True)


def kpis(items):
    cards = "".join(
        f'<div class="kpi-card"><div class="kpi-label">{esc(l)}</div>'
        f'<div class="kpi-value">{esc(v)}</div><div class="kpi-sub">{esc(s)}</div></div>'
        for l, v, s in items
    )
    st.markdown(f'<div class="kpi-row">{cards}</div>', unsafe_allow_html=True)


def deal_cards(df, currency, one_way, by_date=False):
    cards = []
    for _, r in df.iterrows():
        if one_way or pd.isna(r["gr"]):
            dates = f"📅 {short_date(r['isv'])}"
        else:
            dates = f"📅 {short_date(r['isv'])} → {short_date(r['gr'])} · {int(r['dienos'])} d."
        tags = ['<span class="tag tag-direct">Tiesioginis</span>' if r["persedimai"] == 0
                else f'<span class="tag">{int(r["persedimai"])} persėd.</span>']
        if isinstance(r["airline"], str) and r["airline"]:
            tags.append(f'<span class="tag">{esc(r["airline"])}</span>')
        tags.append('<span class="tag tag-cta">Žiūrėti ↗</span>')
        title = f"{short_date(r['isv'])} {r['isv'].year}" if by_date else r["miestas"]
        price = f"{r['price']:,.0f}".replace(",", " ")
        cards.append(
            f'<a class="deal-card" href="{esc(r["nuoroda"])}" target="_blank" rel="noopener">'
            f'<div class="deal-top"><div class="deal-flag">{flag(r["cc"])}</div><div>'
            f'<div class="deal-city">{esc(title)}</div>'
            f'<div class="deal-country">{esc(r["salis"])} · {esc(r["regionas"])}</div></div></div>'
            f'<div class="deal-price">{price} <span>{esc(currency.upper())}</span></div>'
            f'<div class="deal-dates">{dates}</div><div class="deal-tags">{"".join(tags)}</div></a>'
        )
    st.markdown(f'<div class="deal-grid">{"".join(cards)}</div>', unsafe_allow_html=True)


def region_cards(df, currency):
    cards = []
    for reg in REGIONS:
        part = df[df["regionas"] == reg]
        if part.empty:
            continue
        best = part.loc[part["price"].idxmin()]
        cards.append(
            f'<div class="region-card"><div class="region-name">{REGION_ICON[reg]} {esc(reg)}</div>'
            f'<div class="region-price"><span>nuo</span> {money(best["price"], currency)}</div>'
            f'<div class="region-sub">{esc(best["miestas"])} · {part["destination"].nunique()} kryptys</div></div>'
        )
    if cards:
        st.markdown(f'<div class="region-row">{"".join(cards)}</div>', unsafe_allow_html=True)


def show_table(df, currency, one_way):
    price_col = f"Kaina ({currency.upper()})"
    cols = {"miestas": "Kryptis", "salis": "Šalis", "regionas": "Regionas", "price": price_col, "isv": "Išvykimas"}
    if not one_way:
        cols |= {"gr": "Grįžimas", "dienos": "Dienų"}
    cols |= {"persedimai": "Persėdimai", "airline": "Aviakomp.", "nuoroda": "Patikrinti"}
    st.dataframe(
        df[list(cols)].rename(columns=cols), hide_index=True, width="stretch",
        column_config={
            "Išvykimas": st.column_config.DatetimeColumn(format="YYYY-MM-DD HH:mm"),
            "Grįžimas": st.column_config.DatetimeColumn(format="YYYY-MM-DD HH:mm"),
            price_col: st.column_config.NumberColumn(format="%.0f"),
            "Patikrinti": st.column_config.LinkColumn(display_text="Aviasales ↗"),
        },
    )


def month_chart(df, currency):
    m = df.groupby("menuo")["price"].min().reset_index()
    m["Mėnuo"] = m["menuo"].map(month_label)
    m["pigiausias"] = m["price"] == m["price"].min()
    bars = (
        alt.Chart(m).mark_bar(cornerRadiusTopLeft=8, cornerRadiusTopRight=8)
        .encode(
            x=alt.X("Mėnuo:N", sort=list(m["Mėnuo"]), title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("price:Q", title=f"Pigiausia kaina, {currency.upper()}"),
            color=alt.condition("datum.pigiausias", alt.value("#1478ff"), alt.value("#0c356b")),
            tooltip=[alt.Tooltip("Mėnuo:N"), alt.Tooltip("price:Q", title="Kaina", format=".0f")],
        )
    )
    text = bars.mark_text(dy=-8, fontWeight="bold", color="#071f3d").encode(
        text=alt.Text("price:Q", format=".0f"), color=alt.value("#071f3d"))
    st.altair_chart((bars + text).properties(height=300).configure_view(stroke=None), width="stretch")


def daily_chart(df, currency):
    d = df.groupby(df["isv"].dt.normalize())["price"].min().reset_index()
    d.columns = ["Data", "Kaina"]
    base = alt.Chart(d).encode(
        x=alt.X("Data:T", title=None, axis=alt.Axis(format="%m-%d")),
        y=alt.Y("Kaina:Q", title=f"Pigiausia kaina, {currency.upper()}", scale=alt.Scale(zero=False)),
        tooltip=[alt.Tooltip("Data:T", format="%Y-%m-%d"), alt.Tooltip("Kaina:Q", format=".0f")],
    )
    area = base.mark_area(
        line={"color": "#0c356b"},
        color=alt.Gradient(gradient="linear", x1=1, x2=1, y1=1, y2=0,
                           stops=[alt.GradientStop(color="#ffffff", offset=0),
                                  alt.GradientStop(color="#cfe2ff", offset=1)]),
    )
    pts = base.mark_circle(size=50, color="#0c356b")
    low = alt.Chart(d.nsmallest(3, "Kaina")).mark_circle(size=170, color="#1478ff").encode(
        x="Data:T", y="Kaina:Q", tooltip=[alt.Tooltip("Data:T", format="%Y-%m-%d"), "Kaina:Q"])
    st.altair_chart((area + pts + low).properties(height=320).configure_view(stroke=None), width="stretch")


# ============================================================
# Soninis meniu
# ============================================================
places, cities = load_places()

with st.sidebar:
    st.markdown('<div class="brand"><div class="brand-icon">✈️</div><div>Pigūs skrydžiai</div></div>',
                unsafe_allow_html=True)
    view = st.radio("Vaizdas", [VIEW_ANY, VIEW_DEST], key="view", label_visibility="collapsed")

    with st.container(key="card_route"):
        st.markdown('<div class="sidebar-card-title">🧭 Maršrutas</div>', unsafe_allow_html=True)
        origin_label = st.selectbox("Išvykimo oro uostas", list(ORIGINS))
        origin = ORIGINS[origin_label]
        regions = st.pills("Regionai", REGIONS, selection_mode="multi", key="regions",
                           format_func=lambda r: f"{REGION_ICON[r]} {r}",
                           help="Nieko nepasirinkus rodomi visi regionai.") or []
        destination = None
        if view == VIEW_DEST:
            opts = [c for c in cities if not regions or c[2] in regions]
            if opts:
                lookup = {c[0]: c[1] for c in opts}
                dest_label = st.selectbox("Kryptis", list(lookup), index=None, key="dest_sb",
                                          placeholder="Pradėkite rašyti miestą…")
                destination = lookup.get(dest_label)
            else:
                destination = st.text_input("Krypties IATA kodas", max_chars=3,
                                            placeholder="pvz. BCN").upper() or None

    with st.container(key="card_trip"):
        st.markdown('<div class="sidebar-card-title">🧳 Kelionė</div>', unsafe_allow_html=True)
        trip = st.radio("Kelionės tipas", ["Į abi puses", "Į vieną pusę"], horizontal=True)
        one_way = trip == "Į vieną pusę"
        days = (1, 60)
        if not one_way:
            days = st.slider("Trukmė (dienos)", 1, 60, (3, 14))
        n_months = st.slider("Kiek mėnesių į priekį", 1, 12, 6)
        direct = st.checkbox("Tik tiesioginiai skrydžiai")

    with st.container(key="card_filters"):
        st.markdown('<div class="sidebar-card-title">💶 Kaina</div>', unsafe_allow_html=True)
        c1, c2 = st.columns([3, 2])
        max_price = c1.number_input("Iki", min_value=10, value=500, step=10)
        currency = c2.selectbox("Valiuta", ["eur", "usd", "pln"], format_func=str.upper)

    try:
        token = st.secrets.get("TRAVELPAYOUTS_TOKEN", "")
    except Exception:
        token = ""
    with st.expander("⚙️ Išplėstiniai"):
        market = st.text_input("Rinka (market)", value="",
                               help="Pvz. lt, pl, de. Tuščia – numatytoji.") or None
        if not token:
            token = st.text_input("Travelpayouts API raktas", type="password",
                                  help="Geriau įrašykite į Streamlit Secrets kaip TRAVELPAYOUTS_TOKEN")

    search = st.button("🔎  Ieškoti", key="search", width="stretch",
                       disabled=(view == VIEW_DEST and not destination))


# ============================================================
# Pagrindinė dalis
# ============================================================
months = next_months(n_months)
region_txt = ", ".join(regions) if regions else "Visi regionai"
period_chip = f"🗓️ {month_label(months[0])} – {month_label(months[-1])}"
trip_chip = "→ Į vieną pusę" if one_way else f"↔️ {days[0]}–{days[1]} d."

if view == VIEW_ANY:
    hero("🌍", "Bet kur pigiausiai",
         f"Pigiausios kryptys iš {origin_label} per artimiausius {n_months} mėn. Kainos iš Aviasales "
         "paieškų talpyklos, todėl prieš pirkdami patikrinkite paspaudę kortelę.",
         [f"🛫 {origin_label}", f"🌐 {region_txt}", period_chip, trip_chip])
else:
    dest_name = places.get(destination, (destination,))[0] if destination else None
    hero("🎯", f"{origin} → {dest_name}" if dest_name else "Konkreti kryptis",
         "Kada pigiausia skristi: kiekvienos dienos pigiausia kaina, mėnesių palyginimas ir geriausios datos.",
         [f"🛫 {origin_label}", period_chip, trip_chip])

if not token:
    st.markdown(
        '<div class="info-box">🔑 Reikalingas Travelpayouts API raktas. Įrašykite jį į Streamlit Secrets kaip '
        '<b>TRAVELPAYOUTS_TOKEN</b> arba laikinai įklijuokite soniniame meniu → ⚙️ Išplėstiniai. '
        'Raktą gausite nemokamai: travelpayouts.com → Aviasales programa → Profile → API token.</div>',
        unsafe_allow_html=True,
    )
    st.stop()

state_key = "res_any" if view == VIEW_ANY else "res_dest"
params = (origin, destination, tuple(months), one_way, direct, currency, market)

if search:
    df_raw, errors = collect(token, origin, destination, months, one_way, direct, currency,
                             view == VIEW_ANY, market, places)
    st.session_state[state_key] = {"params": params, "df": df_raw, "errors": errors}

res = st.session_state.get(state_key)
if res is None:
    st.markdown('<div class="info-box">👈 Pasirinkite nustatymus ir spauskite <b>Ieškoti</b>.</div>',
                unsafe_allow_html=True)
    st.stop()

for e in res["errors"]:
    st.markdown(f'<div class="warn-box">⚠️ {esc(e)}</div>', unsafe_allow_html=True)
if res["params"] != params:
    st.markdown('<div class="warn-box">Paieškos nustatymai pasikeitė. Spauskite <b>Ieškoti</b>, '
                'kad rezultatai atsinaujintų.</div>', unsafe_allow_html=True)

df = apply_filters(res["df"], one_way, max_price, days, regions)
if df.empty:
    st.markdown('<div class="warn-box">Pagal filtrus nieko nerasta. Padidinkite kainą ar trukmę, '
                'pasirinkite daugiau regionų ar mėnesių.</div>', unsafe_allow_html=True)
    st.stop()

cur = currency
if view == VIEW_ANY:
    best = df.sort_values("price").drop_duplicates("destination")
    top = best.iloc[0]
    m_min = df.groupby("menuo")["price"].min()
    kpis([
        ("Pigiausia kryptis", f"{flag(top['cc'])} {top['miestas']}", money(top["price"], cur)),
        ("Rasta krypčių", str(len(best)), f"{best['salis'].nunique()} šalys"),
        ("Pigiausias mėnuo", month_label(m_min.idxmin()), f"nuo {money(m_min.min(), cur)}"),
        ("10 pigiausių vidurkis", money(best.head(10)["price"].mean(), cur), "geriausios kryptys"),
    ])
    if len(regions) != 1:
        section("Regionai")
        region_cards(best, cur)
    section("🔥 Geriausi pasiūlymai")
    deal_cards(best.head(12), cur, one_way)
    section("Pigiausia kaina pagal mėnesį")
    month_chart(df, cur)
    section("Visos kryptys")
    countries = sorted(c for c in best["salis"].unique() if c)
    pick = st.multiselect("Filtruoti pagal šalį", countries, placeholder="Visos šalys")
    show_table(best[best["salis"].isin(pick)] if pick else best, cur, one_way)
else:
    df = df.sort_values("price")
    top = df.iloc[0]
    m_min = df.groupby("menuo")["price"].min()
    kpis([
        ("Pigiausia kaina", money(top["price"], cur), f"{flag(top['cc'])} {top['miestas']}"),
        ("Geriausia data", top["isv"].strftime("%Y-%m-%d"),
         f"{int(top['dienos'])} d. kelionė" if not one_way and pd.notna(top["dienos"]) else "į vieną pusę"),
        ("Pigiausias mėnuo", month_label(m_min.idxmin()), f"nuo {money(m_min.min(), cur)}"),
        ("Rasta variantų", str(len(df)), f"{df['isv'].dt.normalize().nunique()} skirtingos dienos"),
    ])
    section("📈 Pigiausia kaina kiekvieną dieną")
    daily_chart(df, cur)
    section("🔥 Geriausios datos")
    deal_cards(df.drop_duplicates(["isv", "gr"]).head(8), cur, one_way, by_date=True)
    section("Pagal mėnesį")
    month_chart(df, cur)
    section("20 pigiausių variantų")
    show_table(df.drop_duplicates(["isv", "gr", "price"]).head(20), cur, one_way)
