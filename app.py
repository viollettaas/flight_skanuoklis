"""Pigūs skrydžiai – Streamlit programa.

Funkcijos pagal Skyscanner / Kiwi pavyzdį:
  * „Bet kur“ paieška su regionų filtru (Skyscanner Everywhere / Kiwi Anywhere)
  * keli išvykimo oro uostai vienu metu (Kiwi „netoliese esantys oro uostai“)
  * laisvas laikotarpis (nuo–iki) su greitais pasirinkimais ir kelionės trukme dienomis
  * kainų kalendorius (Skyscanner „Whole month“) ir pigiausias mėnuo
  * rikiavimas Pigiausi / Greičiausi / Geriausi
  * filtrai: persėdimai, kaina, aviakompanijos, savaitės dienos, skrydžio trukmė
  * „Puiki kaina“ žymė, kai kaina gerokai žemesnė už įprastą tai krypčiai

Duomenys: Travelpayouts (Aviasales) Data API. Kainos imamos iš Aviasales
talpyklos (naudotojų paieškos per pastarąsias 2–7 dienas), todėl prieš
perkant tikslią kainą reikia pasitikrinti paspaudus nuorodą.
"""

from __future__ import annotations

import calendar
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
    "Talinas (TLL)": "TLL",
}

MONTHS_LT = ["", "sausis", "vasaris", "kovas", "balandis", "gegužė", "birželis",
             "liepa", "rugpjūtis", "rugsėjis", "spalis", "lapkritis", "gruodis"]
MONTHS_SHORT = ["", "sau", "vas", "kov", "bal", "geg", "bir",
                "lie", "rgp", "rgs", "spa", "lap", "grd"]
WEEKDAYS = ["Pr", "An", "Tr", "Kt", "Pn", "Št", "Sk"]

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
SORTS = {"cheap": "💰 Pigiausi", "fast": "⚡ Greičiausi", "best": "⭐ Geriausi"}
STOPS = {"any": "Bet kiek", "one": "Iki 1", "direct": "Tiesioginiai"}
GOOD_DEAL = 0.20  # „Puiki kaina“, kai bent 20 % pigiau už įprastą krypties kainą

st.set_page_config(page_title="Pigūs skrydžiai", page_icon="✈️", layout="wide",
                   initial_sidebar_state="expanded")

# ============================================================
# CSS (stilius kaip Rinkos pulse)
# ============================================================
CSS = """
<style>
.stApp { background: #f6f9fd; }
.block-container { padding-top: 2.4rem; padding-left: 2rem; padding-right: 2rem; max-width: 100% !important; }

/* ---------- Soninis meniu ---------- */
section[data-testid="stSidebar"] {
    background: radial-gradient(circle at top left, #0c356b 0%, #061d3a 35%, #03162d 100%) !important;
    min-width: 340px !important; max-width: 340px !important;
}
section[data-testid="stSidebar"][aria-expanded="false"] { min-width: 0 !important; max-width: 0 !important; }
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] *,
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] *,
section[data-testid="stSidebar"] [data-testid="stCheckbox"] label *,
section[data-testid="stSidebar"] [data-testid="stSliderThumbValue"],
section[data-testid="stSidebar"] [data-testid="stSliderTickBarMin"],
section[data-testid="stSidebar"] [data-testid="stSliderTickBarMax"],
section[data-testid="stSidebar"] [data-testid="stExpander"] summary * { color: #ffffff !important; }
section[data-testid="stSidebar"] [data-testid="stExpander"] details {
    background: rgba(255,255,255,0.04); border: 1px solid rgba(157,190,230,0.22); border-radius: 12px;
}
section[data-testid="stSidebar"] div[data-baseweb="select"] > div,
section[data-testid="stSidebar"] div[data-baseweb="input"] {
    background: #ffffff !important; border: 1px solid #cbd5e1 !important; border-radius: 12px !important;
}
section[data-testid="stSidebar"] div[data-baseweb="select"] *,
section[data-testid="stSidebar"] div[data-baseweb="input"] input {
    color: #061b34 !important; -webkit-text-fill-color: #061b34 !important;
}
section[data-testid="stSidebar"] div[class*="st-key-card_"] {
    background: rgba(255,255,255,0.055); border: 1px solid rgba(157,190,230,0.28) !important;
    border-radius: 17px; padding: 16px 14px 8px 14px; box-shadow: 0 18px 45px rgba(0,0,0,0.24);
    margin-bottom: 6px;
}
.sidebar-card-title { font-size: 16px; font-weight: 900; color: #fff; margin-bottom: 2px; }
.sidebar-hint { color: #b8c9df !important; font-size: 12px; margin: 4px 0 0 0; }
.brand { display: flex; align-items: center; gap: 12px; font-size: 25px; font-weight: 950; color: #fff; margin: 0 0 10px 0; }
.brand-icon { width: 38px; height: 38px; border-radius: 11px; background: rgba(255,255,255,0.16);
    display: flex; align-items: center; justify-content: center; font-size: 21px; }

/* Navigacija (radio kaip kortelės, kaip Rinkos pulse) */
.st-key-view, .st-key-view > div, .st-key-view [data-testid="stRadio"] { width: 100% !important; }
.st-key-view [role="radiogroup"] { display: flex; flex-direction: column; gap: 10px; width: 100%; }
.st-key-view [role="radiogroup"] > div { width: 100%; }
.st-key-view [role="radiogroup"] label {
    display: flex; min-height: 56px; width: 100%; margin: 0; padding: 0 18px; border-radius: 16px;
    background: rgba(255,255,255,0.055); border: 1px solid rgba(157,190,230,0.26); align-items: center;
    cursor: pointer; box-sizing: border-box; transition: background .12s ease;
}
.st-key-view [role="radiogroup"] label:hover { background: rgba(255,255,255,0.1); }
.st-key-view [role="radiogroup"] label:has(input:checked),
.st-key-view [role="radiogroup"] label[data-selected="true"] {
    background: rgba(20,120,255,0.14); border: 3px solid #68bdff;
}
.st-key-view [role="radiogroup"] label > div > div:first-child:not([data-testid="stMarkdownContainer"]),
.st-key-view [role="radiogroup"] label > div:first-child:not(:has([data-testid="stMarkdownContainer"])) { display: none; }
.st-key-view [role="radiogroup"] label p { font-weight: 900 !important; font-size: 16px !important; margin: 0; color: #fff !important; }
.st-key-view { margin-bottom: 10px; }

/* Mygtukų grupės soniniame meniu (persėdimai, savaitės dienos) */
section[data-testid="stSidebar"] [class*="st-key-f_"] button {
    background: rgba(255,255,255,0.07) !important; border: 1px solid rgba(157,190,230,0.35) !important;
    border-radius: 999px !important; font-weight: 800 !important;
}
section[data-testid="stSidebar"] [class*="st-key-f_"] button * { color: #ffffff !important; }
section[data-testid="stSidebar"] [class*="st-key-f_"] button[kind$="Active"] {
    background: linear-gradient(135deg, #1478ff, #0066ff) !important; border-color: #68bdff !important;
}

/* ---------- Hero + paieškos juosta ---------- */
.hero-card {
    background: linear-gradient(135deg, #0c356b 0%, #061d3a 55%, #03162d 100%);
    border-radius: 22px 22px 0 0; padding: 26px 32px 22px 32px; color: #fff;
}
.hero-inner { display: flex; align-items: center; gap: 18px; }
.hero-icon { width: 58px; height: 58px; border-radius: 16px; background: rgba(255,255,255,0.14);
    display: flex; align-items: center; justify-content: center; font-size: 30px; flex-shrink: 0; }
.hero-title { font-size: 34px; line-height: 1.05; font-weight: 950; color: #fff; margin: 0; padding: 0; }
.hero-text { color: #cfe2ff; margin-top: 6px; font-size: 15px; max-width: 900px; }

.st-key-searchbar {
    background: #ffffff; border: 1px solid #dbe7f5; border-top: none; border-radius: 0 0 22px 22px;
    padding: 18px 22px 16px 22px; box-shadow: 0 14px 34px rgba(8,44,84,0.10); margin-bottom: 6px;
}
.st-key-searchbar [data-testid="stWidgetLabel"] p {
    color: #5b6b82 !important; font-size: 12px !important; font-weight: 900 !important;
    text-transform: uppercase; letter-spacing: .05em;
}
.st-key-searchbar div[data-baseweb="select"] > div,
.st-key-searchbar div[data-baseweb="input"] {
    border-radius: 12px !important; border: 1.5px solid #dbe7f5 !important; background: #f6f9fd !important;
    min-height: 46px;
}
.st-key-searchbar div[data-baseweb="select"] > div:hover,
.st-key-searchbar div[data-baseweb="input"]:hover { border-color: #68bdff !important; }

/* Pagrindinis paieškos mygtukas */
.st-key-search button {
    background: linear-gradient(135deg, #1478ff, #0058e6) !important; color: #fff !important;
    border: none !important; border-radius: 14px !important; min-height: 46px !important; height: 46px;
    font-weight: 950 !important; font-size: 16px !important; box-shadow: 0 8px 20px rgba(20,120,255,0.35);
    transition: transform .12s ease, box-shadow .12s ease; margin-top: 28px;
}
.st-key-search button:hover { transform: translateY(-1px); box-shadow: 0 12px 26px rgba(20,120,255,0.45); }
.st-key-search button:disabled { background: #cbd5e1 !important; box-shadow: none; }
.st-key-search button * { color: #fff !important; }

/* Mygtukų grupės pagrindinėje dalyje (laikotarpis, regionai, kelionės tipas, rikiavimas) */
.st-key-searchbar button[kind^="pills"], .st-key-searchbar button[kind^="segmented"],
.st-key-sort button {
    border-radius: 999px !important; border: 1.5px solid #dbe7f5 !important; background: #ffffff !important;
    color: #0b3f77 !important; font-weight: 800 !important;
}
.st-key-searchbar button[kind$="Active"], .st-key-sort button[kind$="Active"] {
    background: #061b34 !important; border-color: #061b34 !important; color: #fff !important;
}
.st-key-searchbar button[kind$="Active"] *, .st-key-sort button[kind$="Active"] * { color: #fff !important; }
.st-key-sort button { min-height: 44px !important; padding: 0 22px !important; font-size: 15px !important; }

/* ---------- Turinys ---------- */
.info-box { background: #eaf3ff; color: #0b3f77; border: 1px solid #c9dff8; border-radius: 14px;
    padding: 18px 20px; margin-top: 14px; font-weight: 700; }
.warn-box { background: #fff7e6; color: #7a4b00; border: 1px solid #ffe1a8; border-radius: 14px;
    padding: 14px 18px; margin: 10px 0; font-weight: 700; }
.section-title { font-size: 21px; font-weight: 950; color: #071f3d; margin: 28px 0 12px 0; }
.section-sub { color: #5b6b82; font-size: 14px; margin: -8px 0 12px 0; }

.kpi-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 14px; margin-top: 18px; }
.kpi-card { background: #fff; border: 1px solid #dbe7f5; border-radius: 16px; padding: 16px 18px;
    box-shadow: 0 10px 28px rgba(8,44,84,0.06); }
.kpi-label { color: #5b6b82; font-size: 12px; font-weight: 900; text-transform: uppercase; letter-spacing: .05em; }
.kpi-value { color: #071f3d; font-size: 26px; font-weight: 950; margin-top: 4px; line-height: 1.15; }
.kpi-sub { color: #1478ff; font-size: 14px; font-weight: 800; margin-top: 2px; }

.region-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; }
.region-card { background: linear-gradient(160deg, #061d3a, #0c356b); border-radius: 16px;
    padding: 14px 16px; box-shadow: 0 10px 28px rgba(8,44,84,0.15); }
.region-name { font-weight: 900; font-size: 15px; color: #fff; }
.region-price { font-size: 24px; font-weight: 950; margin-top: 6px; color: #fff; }
.region-price span { font-size: 13px; color: #b8c9df; font-weight: 700; }
.region-sub { color: #b8c9df; font-size: 12px; margin-top: 2px; }

.deal-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 16px; }
a.deal-card { position: relative; display: flex; flex-direction: column; text-decoration: none !important;
    background: #fff; border: 1px solid #dbe7f5; border-radius: 18px; padding: 16px 18px 14px 18px;
    box-shadow: 0 10px 28px rgba(8,44,84,0.07);
    transition: transform .12s ease, box-shadow .12s ease, border-color .12s ease; }
a.deal-card:hover { transform: translateY(-3px); box-shadow: 0 18px 36px rgba(8,44,84,0.14); border-color: #68bdff; }
a.deal-card.hot { border: 2px solid #ff7a1a; }
.deal-badge { position: absolute; top: -10px; right: 14px; background: linear-gradient(135deg, #ff7a1a, #ff3d3d);
    color: #fff; font-size: 12px; font-weight: 900; padding: 4px 10px; border-radius: 999px;
    box-shadow: 0 6px 14px rgba(255,90,40,0.35); }
.deal-top { display: flex; align-items: center; gap: 12px; }
.deal-flag { font-size: 30px; line-height: 1; }
.deal-city { color: #071f3d; font-size: 18px; font-weight: 950; line-height: 1.1; }
.deal-country { color: #5b6b82; font-size: 13px; font-weight: 700; }
.deal-route { color: #5b6b82; font-size: 12px; font-weight: 800; margin-top: 10px; letter-spacing: .03em; }
.deal-price { color: #0066ff; font-size: 32px; font-weight: 950; margin-top: 4px; line-height: 1; }
.deal-price span { font-size: 15px; color: #5b6b82; font-weight: 800; }
.deal-was { color: #94a3b8; font-size: 13px; font-weight: 700; text-decoration: line-through; margin-left: 6px; }
.deal-dates { color: #34435a; font-size: 14px; font-weight: 700; margin-top: 10px; }
.deal-tags { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }
.tag { background: #eef4fb; color: #34435a; border-radius: 999px; padding: 3px 10px; font-size: 12px; font-weight: 800; }
.tag-direct { background: #e3fbf1; color: #067a4f; }
.deal-cta { margin-top: 14px; background: #061b34; color: #fff; text-align: center; border-radius: 12px;
    padding: 10px 0; font-weight: 900; font-size: 14px; transition: background .12s ease; }
a.deal-card:hover .deal-cta { background: linear-gradient(135deg, #1478ff, #0058e6); }

[data-testid="stDataFrame"] { border: 1px solid #dbe7f5; border-radius: 14px; overflow: hidden;
    box-shadow: 0 10px 28px rgba(8,44,84,0.06); background: #fff; }
[data-testid="stVegaLiteChart"], [data-testid="stArrowVegaLiteChart"] {
    background: #fff; border: 1px solid #dbe7f5; border-radius: 16px; padding: 14px;
    box-shadow: 0 10px 28px rgba(8,44,84,0.06);
}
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


def month_label(ym: str) -> str:
    y, m = ym.split("-")
    return f"{y} {MONTHS_LT[int(m)]}"


def short_date(ts) -> str:
    return f"{WEEKDAYS[ts.weekday()]}, {ts.day} {MONTHS_SHORT[ts.month]}" if pd.notna(ts) else ""


def money(v, cur) -> str:
    return f"{v:,.0f}".replace(",", " ") + f" {cur.upper()}"


def hours(minutes) -> str:
    if minutes is None or pd.isna(minutes):
        return ""
    h, m = divmod(int(minutes), 60)
    return f"{h} val. {m:02d} min."


def months_between(start: dt.date, end: dt.date) -> list[str]:
    out, y, m = [], start.year, start.month
    while (y, m) <= (end.year, end.month):
        out.append(f"{y:04d}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def month_end(d: dt.date) -> dt.date:
    return d.replace(day=calendar.monthrange(d.year, d.month)[1])


def preset_range(name: str) -> tuple[dt.date, dt.date]:
    today = dt.date.today()
    tomorrow = today + dt.timedelta(days=1)
    if name == "Šį mėnesį":
        return tomorrow, max(month_end(today), tomorrow + dt.timedelta(days=6))
    if name == "Kitą mėnesį":
        first = month_end(today) + dt.timedelta(days=1)
        return first, month_end(first)
    if name == "3 mėn.":
        return tomorrow, today + dt.timedelta(days=90)
    if name == "6 mėn.":
        return tomorrow, today + dt.timedelta(days=182)
    if name == "Vasarą":
        y = today.year if today.month < 8 else today.year + 1
        return max(dt.date(y, 6, 1), tomorrow), dt.date(y, 8, 31)
    return tomorrow, today + dt.timedelta(days=364)  # Visus metus


PRESETS = ["Šį mėnesį", "Kitą mėnesį", "3 mėn.", "6 mėn.", "Vasarą", "Visus metus"]


def _apply_preset():
    p = st.session_state.get("preset")
    if p:
        st.session_state["period"] = preset_range(p)


def _clear_preset():
    st.session_state["preset"] = None


# ============================================================
# Duomenų paruošimas
# ============================================================
def to_frame(rows: list[dict], places: dict) -> pd.DataFrame:
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows)
    for col in ("return_at", "airline", "transfers", "link", "duration", "duration_to"):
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
    dur_to = pd.to_numeric(df["duration_to"], errors="coerce")
    df["trukme"] = dur_to.fillna(pd.to_numeric(df["duration"], errors="coerce"))
    df = df.dropna(subset=["isv", "price"])
    # Įprasta krypties kaina – mediana per visus rastus variantus
    df["iprasta"] = df.groupby(["origin", "destination"])["price"].transform("median")
    df["nuolaida"] = (1 - df["price"] / df["iprasta"]).where(df.groupby(["origin", "destination"])["price"]
                                                             .transform("count") >= 3, 0).fillna(0)
    return df


def apply_filters(df, f) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame()
    out = df[(df["price"] <= f["max_price"])
             & (df["isv"].dt.date >= f["start"]) & (df["isv"].dt.date <= f["end"])]
    if not f["one_way"]:
        out = out[out["dienos"].between(*f["days"])]
    if f["regions"]:
        out = out[out["regionas"].isin(f["regions"])]
    if f["stops"] == "direct":
        out = out[out["persedimai"] == 0]
    elif f["stops"] == "one":
        out = out[out["persedimai"] <= 1]
    if f["weekdays"]:
        out = out[out["isv"].dt.weekday.isin([WEEKDAYS.index(w) for w in f["weekdays"]])]
    if f["airlines"]:
        out = out[out["airline"].isin(f["airlines"])]
    if f["max_hours"] is not None:
        out = out[out["trukme"].isna() | (out["trukme"] <= f["max_hours"] * 60)]
    return out


def sort_df(df, how) -> pd.DataFrame:
    if df.empty:
        return df
    df = df.copy()
    pm = df["price"].median() or 1
    dm = df["trukme"].median()
    dur_part = (df["trukme"] / dm).fillna(1) if pd.notna(dm) and dm else 1
    df["balas"] = df["price"] / pm + 0.5 * dur_part + 0.15 * df["persedimai"]
    if how == "fast":
        return df.sort_values(["trukme", "price"], na_position="last")
    if how == "best":
        return df.sort_values(["balas", "price"])
    return df.sort_values(["price", "trukme"], na_position="last")


def collect(token, origins, destination, months, one_way, direct, currency, unique, market, places):
    rows, errors = [], []
    jobs = [(o, m) for o in origins for m in months]
    bar = st.progress(0.0, text="Ieškau kainų…")
    for i, (o, m) in enumerate(jobs, 1):
        try:
            rows += fetch_prices(token, o, destination, m, one_way, direct, currency, unique, market)
        except ApiError as e:
            errors.append(str(e))
            if "raktas" in str(e):
                break
        bar.progress(i / len(jobs), text=f"Patikrinta: {o}, {month_label(m)}")
    bar.empty()
    return to_frame(rows, places), list(dict.fromkeys(errors))


# ============================================================
# HTML komponentai
# ============================================================
def section(title, sub=None):
    st.markdown(f'<div class="section-title">{esc(title)}</div>', unsafe_allow_html=True)
    if sub:
        st.markdown(f'<div class="section-sub">{esc(sub)}</div>', unsafe_allow_html=True)


def box(text, kind="info"):
    st.markdown(f'<div class="{kind}-box">{text}</div>', unsafe_allow_html=True)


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
        tags = ['<span class="tag tag-direct">✈ Tiesioginis</span>' if r["persedimai"] == 0
                else f'<span class="tag">{int(r["persedimai"])} persėd.</span>']
        if pd.notna(r["trukme"]):
            tags.append(f'<span class="tag">⏱ {hours(r["trukme"])}</span>')
        if isinstance(r["airline"], str) and r["airline"]:
            tags.append(f'<span class="tag">{esc(r["airline"])}</span>')
        hot = r["nuolaida"] >= GOOD_DEAL
        badge = f'<div class="deal-badge">🔥 −{r["nuolaida"]:.0%} nuo įprastos</div>' if hot else ""
        was = (f'<span class="deal-was">{r["iprasta"]:,.0f}</span>'.replace(",", " ") if hot else "")
        title = f"{short_date(r['isv'])} {r['isv'].year}" if by_date else r["miestas"]
        price = f"{r['price']:,.0f}".replace(",", " ")
        cards.append(
            f'<a class="deal-card{" hot" if hot else ""}" href="{esc(r["nuoroda"])}" target="_blank" rel="noopener">'
            f'{badge}<div class="deal-top"><div class="deal-flag">{flag(r["cc"])}</div><div>'
            f'<div class="deal-city">{esc(title)}</div>'
            f'<div class="deal-country">{esc(r["salis"])} · {esc(r["regionas"])}</div></div></div>'
            f'<div class="deal-route">{esc(r["origin"])} → {esc(r["destination"])}</div>'
            f'<div class="deal-price">{price} <span>{esc(currency.upper())}</span>{was}</div>'
            f'<div class="deal-dates">{dates}</div><div class="deal-tags">{"".join(tags)}</div>'
            f'<div class="deal-cta">Tikrinti kainą ↗</div></a>'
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
    cols = {"origin": "Iš", "miestas": "Kryptis", "salis": "Šalis", "regionas": "Regionas",
            "price": price_col, "isv": "Išvykimas"}
    if not one_way:
        cols |= {"gr": "Grįžimas", "dienos": "Dienų"}
    cols |= {"persedimai": "Persėdimai", "trukme_h": "Skrydis (val.)", "airline": "Aviakomp.",
             "nuoroda": "Patikrinti"}
    view = df.assign(trukme_h=(df["trukme"] / 60).round(1))
    st.dataframe(
        view[list(cols)].rename(columns=cols), hide_index=True, width="stretch",
        column_config={
            "Išvykimas": st.column_config.DatetimeColumn(format="YYYY-MM-DD HH:mm"),
            "Grįžimas": st.column_config.DatetimeColumn(format="YYYY-MM-DD HH:mm"),
            price_col: st.column_config.NumberColumn(format="%.0f"),
            "Skrydis (val.)": st.column_config.NumberColumn(format="%.1f"),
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
    text = bars.mark_text(dy=-8, fontWeight="bold").encode(
        text=alt.Text("price:Q", format=".0f"), color=alt.value("#071f3d"))
    st.altair_chart((bars + text).properties(height=280).configure_view(stroke=None), width="stretch")


def price_calendar(df, currency, start, end):
    """Skyscanner „Whole month“ stiliaus kalendorius: kiekvienos dienos pigiausia kaina."""
    d = df.groupby(df["isv"].dt.normalize())["price"].min().rename("Kaina").reset_index()
    d.columns = ["Data", "Kaina"]
    days = pd.DataFrame({"Data": pd.date_range(start, end, freq="D")})
    d = days.merge(d, on="Data", how="left")
    first_wd = d["Data"].dt.to_period("M").dt.start_time.dt.weekday
    d["Mėnuo"] = d["Data"].dt.strftime("%Y-%m").map(month_label)
    d["Savaitė"] = (d["Data"].dt.day + first_wd - 1) // 7
    d["Diena"] = d["Data"].dt.weekday.map(lambda i: WEEKDAYS[i])
    d["Nr"] = d["Data"].dt.day
    d["Kainos tekstas"] = d["Kaina"].map(lambda v: f"{v:.0f}" if pd.notna(v) else "")
    order = list(dict.fromkeys(d["Mėnuo"]))
    lo, hi = d["Kaina"].min(), d["Kaina"].max()
    if pd.isna(lo):
        return
    base = alt.Chart(d).encode(
        x=alt.X("Diena:N", sort=WEEKDAYS, title=None,
                axis=alt.Axis(orient="top", labelAngle=0, ticks=False, domain=False, labelFontWeight="bold")),
        y=alt.Y("Savaitė:O", axis=None),
    )
    rect = base.mark_rect(cornerRadius=7, stroke="#ffffff", strokeWidth=3).encode(
        color=alt.condition(
            "isValid(datum.Kaina)",
            alt.Color("Kaina:Q", scale=alt.Scale(domain=[lo, (lo + hi) / 2, hi],
                                                  range=["#22c55e", "#facc15", "#ef4444"]),
                      legend=alt.Legend(title=f"Kaina, {currency.upper()}", orient="bottom", gradientLength=260)),
            alt.value("#eef2f7"),
        ),
        tooltip=[alt.Tooltip("Data:T", format="%Y-%m-%d"), alt.Tooltip("Kaina:Q", format=".0f")],
    )
    nr = base.mark_text(dy=-9, fontSize=10, color="#34435a").encode(text="Nr:Q")
    price = base.mark_text(dy=7, fontSize=11, fontWeight="bold", color="#071f3d").encode(text="Kainos tekstas:N")
    chart = (
        alt.layer(rect, nr, price).properties(width=250, height=200)
        .facet(facet=alt.Facet("Mėnuo:N", sort=order, title=None,
                               header=alt.Header(labelFontSize=15, labelFontWeight="bold", labelColor="#071f3d")),
               columns=3, spacing=24)
        .configure_view(stroke=None)
    )
    st.altair_chart(chart)


# ============================================================
# Soninis meniu – navigacija ir filtrai
# ============================================================
places, cities = load_places()

if "period" not in st.session_state:
    st.session_state["period"] = preset_range("3 mėn.")
    st.session_state["preset"] = "3 mėn."

with st.sidebar:
    st.markdown('<div class="brand"><div class="brand-icon">✈️</div><div>Pigūs skrydžiai</div></div>',
                unsafe_allow_html=True)
    view = st.radio("Vaizdas", [VIEW_ANY, VIEW_DEST], key="view", label_visibility="collapsed")

    with st.container(key="card_stops"):
        st.markdown('<div class="sidebar-card-title">🔁 Persėdimai</div>', unsafe_allow_html=True)
        stops = st.segmented_control("Persėdimai", list(STOPS), format_func=STOPS.get, default="any",
                                     key="f_stops", label_visibility="collapsed") or "any"
        st.markdown('<div class="sidebar-hint">„Tiesioginiai“ ieško tik tiesioginių skrydžių API lygiu.</div>',
                    unsafe_allow_html=True)

    with st.container(key="card_price"):
        st.markdown('<div class="sidebar-card-title">💶 Kaina</div>', unsafe_allow_html=True)
        max_price = st.slider("Maksimali kaina", 20, 2000, 600, step=10)
        currency = st.selectbox("Valiuta", ["eur", "usd", "pln"], format_func=str.upper)

    with st.container(key="card_time"):
        st.markdown('<div class="sidebar-card-title">🕑 Laikas</div>', unsafe_allow_html=True)
        weekdays = st.pills("Išvykimo dienos", WEEKDAYS, selection_mode="multi", key="f_weekdays",
                            help="Nieko nepasirinkus – visos dienos.") or []
        max_hours = st.slider("Maks. skrydžio trukmė (val.)", 1, 40, 40)
        max_hours = None if max_hours >= 40 else max_hours

    airline_box = st.container(key="card_airlines")

    try:
        token = st.secrets.get("TRAVELPAYOUTS_TOKEN", "")
    except Exception:
        token = ""
    with st.expander("⚙️ Išplėstiniai"):
        market = st.text_input("Rinka (market)", value="", help="Pvz. lt, pl, de. Tuščia – numatytoji.") or None
        if not token:
            token = st.text_input("Travelpayouts API raktas", type="password",
                                  help="Geriau įrašykite į Streamlit Secrets kaip TRAVELPAYOUTS_TOKEN")


# ============================================================
# Hero + paieškos juosta (kaip Skyscanner / Kiwi)
# ============================================================
if view == VIEW_ANY:
    icon, title, text = ("🌍", "Kur skristi pigiausiai?",
                         "Pasirinkite, iš kur ir kada skrendate. Rasime pigiausias kryptis visame pasaulyje "
                         "arba pasirinktuose regionuose.")
else:
    icon, title, text = ("🎯", "Kada pigiausia skristi?",
                         "Pasirinkite kryptį ir laikotarpį. Parodysime kiekvienos dienos kainą kalendoriuje, "
                         "pigiausią mėnesį ir geriausias datas.")
st.markdown(
    f'<div class="hero-card"><div class="hero-inner"><div class="hero-icon">{icon}</div><div>'
    f'<h1 class="hero-title">{esc(title)}</h1><div class="hero-text">{esc(text)}</div></div></div></div>',
    unsafe_allow_html=True,
)

with st.container(key="searchbar"):
    c_from, c_to, c_when, c_btn = st.columns([1.35, 1.6, 1.25, 0.8], vertical_alignment="top")
    origin_labels = c_from.multiselect("Iš", list(ORIGINS), default=["Vilnius (VNO)"], key="origins",
                                       placeholder="Pasirinkite oro uostą", max_selections=3)
    origins = [ORIGINS[o] for o in origin_labels]

    destination, regions = None, []
    with c_to:
        if view == VIEW_ANY:
            regions = st.multiselect("Į", REGIONS, key="regions", placeholder="🌍 Bet kur",
                                     format_func=lambda r: f"{REGION_ICON[r]} {r}")
        else:
            lookup = {c[0]: c[1] for c in cities}
            if lookup:
                dest_label = st.selectbox("Į", list(lookup), index=None, key="dest_sb",
                                          placeholder="Miestas, pvz. Barcelona")
                destination = lookup.get(dest_label)
            else:
                destination = st.text_input("Į (IATA kodas)", max_chars=3, placeholder="pvz. BCN").upper() or None

    period = c_when.date_input("Išvykimas nuo – iki", key="period", format="YYYY-MM-DD",
                               min_value=dt.date.today(), max_value=dt.date.today() + dt.timedelta(days=365),
                               on_change=_clear_preset)
    if isinstance(period, (tuple, list)) and len(period) == 2:
        start, end = period
    else:  # vartotojas dar renkasi antrą datą
        start = period[0] if isinstance(period, (tuple, list)) and period else dt.date.today()
        end = start + dt.timedelta(days=30)

    with c_btn:
        search = st.button("🔎  Ieškoti", key="search", width="stretch",
                           disabled=not origins or (view == VIEW_DEST and not destination))

    r1, r2, r3 = st.columns([1.1, 2.6, 1.6], vertical_alignment="bottom")
    trip = r1.segmented_control("Kelionė", ["↔ Į abi puses", "→ Į vieną pusę"], default="↔ Į abi puses",
                                key="trip") or "↔ Į abi puses"
    one_way = trip.startswith("→")
    r2.pills("Greitas laikotarpis", PRESETS, key="preset", on_change=_apply_preset)
    days = (1, 60)
    if not one_way:
        days = r3.slider("Kelionės trukmė (dienos)", 1, 30, (3, 10), key="days")
    else:
        r3.markdown("")

if not token:
    box('🔑 Reikalingas Travelpayouts API raktas. Įrašykite jį į Streamlit Secrets kaip <b>TRAVELPAYOUTS_TOKEN</b> '
        'arba laikinai įklijuokite soniniame meniu → ⚙️ Išplėstiniai. Raktą gausite nemokamai: '
        'travelpayouts.com → Aviasales programa → Profile → API token.')
    st.stop()

# ============================================================
# Paieška ir rezultatai
# ============================================================
state_key = "res_any" if view == VIEW_ANY else "res_dest"
months = months_between(start, end)
direct = stops == "direct"
params = (tuple(origins), destination, tuple(months), one_way, direct, currency, market)

if search:
    df_raw, errors = collect(token, origins, destination, months, one_way, direct, currency,
                             view == VIEW_ANY, market, places)
    st.session_state[state_key] = {"params": params, "df": df_raw, "errors": errors}

res = st.session_state.get(state_key)
if res is None:
    box("👆 Pasirinkite, iš kur, kur ir kada skrendate, ir spauskite <b>Ieškoti</b>.")
    st.stop()

for e in res["errors"]:
    box(f"⚠️ {esc(e)}", "warn")
if res["params"] != params:
    box("Paieškos parametrai pasikeitė (oro uostai, kryptis, laikotarpis, kelionės tipas ar valiuta). "
        "Spauskite <b>Ieškoti</b>, kad rezultatai atsinaujintų.", "warn")

raw = res["df"]
if raw is not None and not raw.empty:
    with airline_box:
        st.markdown('<div class="sidebar-card-title">🛩️ Aviakompanijos</div>', unsafe_allow_html=True)
        airlines = st.multiselect("Aviakompanijos", sorted(raw["airline"].dropna().unique()),
                                  placeholder="Visos", label_visibility="collapsed", key="f_airlines")
else:
    airlines = []

flt = dict(max_price=max_price, start=start, end=end, one_way=one_way, days=days, regions=regions,
           stops=stops, weekdays=weekdays, airlines=airlines, max_hours=max_hours)
df = apply_filters(raw, flt)
if df.empty:
    box("Pagal filtrus nieko nerasta. Padidinkite kainą ar laikotarpį, pakeiskite trukmę "
        "arba pasirinkite daugiau regionų.", "warn")
    st.stop()

cur = currency
st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
sort = st.segmented_control("Rikiuoti", list(SORTS), format_func=SORTS.get, default="cheap",
                            key="sort", label_visibility="collapsed") or "cheap"
ordered = sort_df(df, sort)
hot_count = int((df["nuolaida"] >= GOOD_DEAL).sum())

if view == VIEW_ANY:
    best = ordered.drop_duplicates("destination")
    cheapest = df.loc[df["price"].idxmin()]
    m_min = df.groupby("menuo")["price"].min()
    kpis([
        ("Pigiausia kryptis", f"{flag(cheapest['cc'])} {cheapest['miestas']}", money(cheapest["price"], cur)),
        ("Rasta krypčių", str(best["destination"].nunique()), f"{best['salis'].nunique()} šalys"),
        ("Pigiausias mėnuo", month_label(m_min.idxmin()), f"nuo {money(m_min.min(), cur)}"),
        ("Puikios kainos", str(hot_count), f"≥ {GOOD_DEAL:.0%} pigiau nei įprastai"),
    ])
    if len(regions) != 1:
        section("Regionai", "Pigiausia kaina kiekviename regione")
        region_cards(df.sort_values("price").drop_duplicates("destination"), cur)
    section(f"🔥 Geriausi pasiūlymai · {SORTS[sort]}", "Paspauskite kortelę, kad patikrintumėte tikslią kainą Aviasales")
    deal_cards(best.head(12), cur, one_way)
    section("Pigiausia kaina pagal mėnesį")
    month_chart(df, cur)
    section("Visos kryptys")
    countries = sorted(c for c in best["salis"].unique() if c)
    pick = st.multiselect("Filtruoti pagal šalį", countries, placeholder="Visos šalys")
    show_table(best[best["salis"].isin(pick)] if pick else best, cur, one_way)
else:
    cheapest = df.loc[df["price"].idxmin()]
    m_min = df.groupby("menuo")["price"].min()
    dest_name = places.get(destination, (destination,))[0]
    kpis([
        ("Pigiausia kaina", money(cheapest["price"], cur), f"{flag(cheapest['cc'])} {dest_name}"),
        ("Geriausia data", cheapest["isv"].strftime("%Y-%m-%d"),
         f"{int(cheapest['dienos'])} d. kelionė" if not one_way and pd.notna(cheapest["dienos"]) else "į vieną pusę"),
        ("Pigiausias mėnuo", month_label(m_min.idxmin()), f"nuo {money(m_min.min(), cur)}"),
        ("Įprasta kaina", money(df["price"].median(), cur), f"{df['isv'].dt.normalize().nunique()} skirtingos dienos"),
    ])
    section("📅 Kainų kalendorius", "Pigiausia kaina kiekvieną išvykimo dieną: žalia – pigu, raudona – brangu, pilka – kainų nėra")
    price_calendar(df, cur, start, end)
    section(f"🔥 Geriausios datos · {SORTS[sort]}")
    deal_cards(ordered.drop_duplicates(["isv", "gr"]).head(8), cur, one_way, by_date=True)
    section("Pigiausia kaina pagal mėnesį")
    month_chart(df, cur)
    section("Visi variantai")
    show_table(ordered.drop_duplicates(["origin", "isv", "gr", "price"]).head(100), cur, one_way)
