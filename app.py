"""Pigūs skrydžiai – Streamlit programa.

Sąsaja sukurta pagal Google Flights, Skyscanner ir Kiwi principus:
  * paieška vyksta automatiškai pakeitus bet kurį parametrą (kaip Google Flights)
  * „Į“ laukelyje galima rinktis „🌍 Bet kur“ arba konkretų miestą (Skyscanner Everywhere)
  * regionai – vienu paspaudimu įjungiami mygtukai (Skyscanner Explore)
  * keli išvykimo oro uostai vienu metu (Kiwi „netoliese esantys oro uostai“)
  * laikotarpis nuo–iki su greitais pasirinkimais ir kelionės trukme dienomis (Kiwi)
  * filtrų mygtukai virš rezultatų su iškylančiais langais (Google Flights)
  * rikiavimo skirtukai su kaina kiekviename (Skyscanner Geriausi / Pigiausi / Greičiausi)
  * kainų kalendorius (Skyscanner „Whole month“) ir kainų lygio juosta (Google Flights)
  * nuolaida nuo įprastos krypties kainos (kaip Going / Hopper)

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

# Šalių kodai (ISO 3166-1 alpha-2) pagal regionus.
# Kipras ir Turkija priskirti Europai, Kaukazas – Vidurinei Azijai.
REGION_CODES = {
    "Europa": "AD AL AT AX BA BE BG BY CH CY CZ DE DK EE ES FI FO FR GB GG GI GR HR HU IE IM IS IT "
              "JE LI LT LU LV MC MD ME MK MT NL NO PL PT RO RS RU SE SI SJ SK SM TR UA XK",
    "Artimieji Rytai": "AE BH IL IQ IR JO KW LB OM PS QA SA SY YE",
    "Vidurinė Azija": "AF AM AZ GE KG KZ TJ TM UZ",
    "Azija": "BD BN BT CC CN CX HK ID IN IO JP KH KP KR LA LK MM MN MO MV MY NP PH PK SG TH TW VN",
    "Afrika": "AO BF BI BJ BW CD CF CG CI CM CV DJ DZ EG ER ET GA GH GM GN GQ GW KE KM LR LS LY MA "
              "MG ML MR MU MW MZ NA NE NG RE RW SC SD SH SL SN SO SS ST SZ TD TG TN TZ UG YT ZA ZM ZW",
    "Šiaurės Amerika": "AG AI AW BB BL BM BQ BS BZ CA CR CU CW DM DO GD GL GP GT HN HT JM KN KY LC "
                       "MF MQ MS MX NI PA PM PR SV TC TT US VC VG VI",
    "Pietų Amerika": "AR BO BR CL CO EC FK GF GS GY PE PY SR UY VE",
    "Okeanija": "AS AU CK FJ FM GU KI MH MP NC NF NR NU NZ PF PG PW SB TK TO TV VU WF WS",
}
REGION_OF = {cc: reg for reg, codes in REGION_CODES.items() for cc in codes.split()}
REGIONS = list(REGION_CODES)
REGION_ICON = {"Europa": "🏰", "Artimieji Rytai": "🕌", "Vidurinė Azija": "🐪", "Azija": "🏯",
               "Afrika": "🦁", "Šiaurės Amerika": "🗽", "Pietų Amerika": "🌴", "Okeanija": "🏝️"}

ANYWHERE = "🌍  Bet kur"
VIEW_ANY = "🌍  Bet kur pigiausiai"
VIEW_DEST = "🎯  Konkreti kryptis"
SORTS = {"cheap": "💰 Pigiausi", "best": "⭐ Geriausi", "fast": "⚡ Greičiausi"}
STOPS = {"any": "Bet kiek", "one": "Iki 1", "direct": "Tik tiesioginiai"}
PRESETS = ["Šį mėnesį", "Kitą mėnesį", "3 mėn.", "6 mėn.", "Vasarą", "Visus metus"]
GREAT_DEAL, GOOD_DEAL = 0.20, 0.10   # nuolaida nuo įprastos krypties kainos
MAX_HOURS = 40
MAX_PRICE = 2000

FILTER_DEFAULTS = {"f_stops": "any", "f_price": MAX_PRICE, "f_airlines": [], "f_weekdays": [],
                   "f_hours": MAX_HOURS, "f_deals": False}

st.set_page_config(page_title="Pigūs skrydžiai", page_icon="✈️", layout="wide",
                   initial_sidebar_state="expanded")

# ============================================================
# CSS (spalvos ir sidebar kaip Rinkos pulse)
# ============================================================
CSS = """
<style>
.stApp { background: #f4f7fb; }
.block-container { padding-top: 3.4rem; padding-left: 2rem; padding-right: 2rem; max-width: 100% !important; }

/* ---------- Soninis meniu ---------- */
section[data-testid="stSidebar"] {
    background: radial-gradient(circle at top left, #0c356b 0%, #061d3a 35%, #03162d 100%) !important;
    min-width: 320px !important; max-width: 320px !important;
}
section[data-testid="stSidebar"][aria-expanded="false"] { min-width: 0 !important; max-width: 0 !important; }
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] *,
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] *,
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
.brand { display: flex; align-items: center; gap: 12px; font-size: 25px; font-weight: 950; color: #fff; margin: 0 0 12px 0; }
.brand-icon { width: 38px; height: 38px; border-radius: 11px; background: rgba(255,255,255,0.16);
    display: flex; align-items: center; justify-content: center; font-size: 21px; }
.side-card { background: rgba(255,255,255,0.055); border: 1px solid rgba(157,190,230,0.28);
    border-radius: 17px; padding: 14px 16px; margin: 14px 0; color: #cfe2ff; font-size: 13px; line-height: 1.55; }
.side-card b { color: #fff; }
.side-title { color: #fff; font-weight: 900; font-size: 15px; margin-bottom: 6px; }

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

/* ---------- Hero + paieškos kortelė ---------- */
.hero-card {
    background: linear-gradient(135deg, #0c356b 0%, #061d3a 55%, #03162d 100%);
    border-radius: 22px 22px 0 0; padding: 24px 30px 20px 30px;
}
.hero-inner { display: flex; align-items: center; gap: 16px; }
.hero-icon { width: 54px; height: 54px; border-radius: 16px; background: rgba(255,255,255,0.14);
    display: flex; align-items: center; justify-content: center; font-size: 28px; flex-shrink: 0; }
.hero-title, h1.hero-title, .hero-title * { font-size: 32px; line-height: 1.05; font-weight: 950; color: #fff !important; margin: 0; padding: 0; }
.hero-text { color: #cfe2ff; margin-top: 6px; font-size: 15px; }

.st-key-searchbar {
    background: #ffffff; border: 1px solid #dbe7f5; border-top: none; border-radius: 0 0 22px 22px;
    padding: 14px 22px 16px 22px; box-shadow: 0 14px 34px rgba(8,44,84,0.10); gap: 0.6rem;
}
.st-key-searchbar [data-testid="stWidgetLabel"] p {
    color: #5b6b82 !important; font-size: 12px !important; font-weight: 900 !important;
    text-transform: uppercase; letter-spacing: .05em;
}
.st-key-searchbar div[data-baseweb="select"] > div,
.st-key-searchbar div[data-baseweb="input"] {
    border-radius: 12px !important; border: 1.5px solid #dbe7f5 !important; background: #f6f9fd !important;
    min-height: 48px;
}
.st-key-searchbar div[data-baseweb="select"] > div:hover,
.st-key-searchbar div[data-baseweb="input"]:hover { border-color: #1478ff !important; }
.st-key-searchbar div[data-baseweb="select"] > div:focus-within,
.st-key-searchbar div[data-baseweb="input"]:focus-within { border-color: #1478ff !important;
    box-shadow: 0 0 0 3px rgba(20,120,255,0.15); }

/* Visi „čipų“ mygtukai (kelionės tipas, laikotarpis, regionai, rikiavimas) */
.st-key-trip button, .st-key-preset button, .st-key-regions button, .st-key-sort button,
.st-key-f_stops button, .st-key-f_weekdays button, [class*="st-key-everywhere"] button {
    border-radius: 999px !important; border: 1.5px solid #dbe7f5 !important; background: #ffffff !important;
    color: #0b3f77 !important; font-weight: 800 !important; min-height: 36px;
    transition: border-color .1s ease, background .1s ease;
}
.st-key-trip button:hover, .st-key-preset button:hover, .st-key-regions button:hover, .st-key-sort button:hover,
.st-key-f_stops button:hover, .st-key-f_weekdays button:hover, [class*="st-key-everywhere"] button:hover {
    border-color: #1478ff !important; background: #f2f8ff !important;
}
.st-key-trip button:is([aria-checked="true"],[aria-pressed="true"],[data-selected="true"]), .st-key-preset button:is([aria-checked="true"],[aria-pressed="true"],[data-selected="true"]),
.st-key-regions button:is([aria-checked="true"],[aria-pressed="true"],[data-selected="true"]), .st-key-sort button:is([aria-checked="true"],[aria-pressed="true"],[data-selected="true"]),
.st-key-f_stops button:is([aria-checked="true"],[aria-pressed="true"],[data-selected="true"]), .st-key-f_weekdays button:is([aria-checked="true"],[aria-pressed="true"],[data-selected="true"]),
.st-key-everywhere_on button,
.st-key-trip button[kind$="Active"], .st-key-preset button[kind$="Active"],
.st-key-regions button[kind$="Active"], .st-key-sort button[kind$="Active"] {
    background: #061b34 !important; border-color: #061b34 !important; color: #fff !important;
}
.st-key-trip button:is([aria-checked="true"],[aria-pressed="true"],[data-selected="true"]) *, .st-key-preset button:is([aria-checked="true"],[aria-pressed="true"],[data-selected="true"]) *,
.st-key-regions button:is([aria-checked="true"],[aria-pressed="true"],[data-selected="true"]) *, .st-key-sort button:is([aria-checked="true"],[aria-pressed="true"],[data-selected="true"]) *,
.st-key-f_stops button:is([aria-checked="true"],[aria-pressed="true"],[data-selected="true"]) *, .st-key-f_weekdays button:is([aria-checked="true"],[aria-pressed="true"],[data-selected="true"]) *,
.st-key-everywhere_on button * { color: #fff !important; }
[class*="st-key-everywhere"] button { white-space: nowrap; min-height: 36px !important; }
.st-key-trip button { white-space: nowrap; }
.st-key-sort button { min-height: 52px !important; padding: 0 24px !important; font-size: 15px !important; }

/* „Visur“ žymė – kai nepasirinktas joks regionas */
.everywhere { display: inline-flex; align-items: center; gap: 6px; border-radius: 999px; padding: 7px 14px;
    font-weight: 800; font-size: 14px; border: 1.5px solid #dbe7f5; color: #0b3f77; background: #fff; white-space: nowrap; }
.everywhere.on { background: #061b34; color: #fff; border-color: #061b34; }

/* ---------- Filtrų juosta (Google Flights stilius) ---------- */
.st-key-filterbar { background: #ffffff; border: 1px solid #dbe7f5; border-radius: 16px; padding: 10px 14px;
    box-shadow: 0 8px 22px rgba(8,44,84,0.06); margin-top: 16px; }
[class*="st-key-chip_"] button {
    border-radius: 999px !important; border: 1.5px solid #dbe7f5 !important; background: #fff !important;
    color: #0b3f77 !important; font-weight: 800 !important; min-height: 40px !important; white-space: nowrap;
}
[class*="st-key-chip_"] button:hover { border-color: #1478ff !important; background: #f2f8ff !important; }
[class*="st-key-chip_on_"] button { background: #e8f1ff !important; border-color: #1478ff !important; color: #0058e6 !important; }
[class*="st-key-chip_"] button * { color: inherit !important; }
.st-key-chip_clear button { border-style: dashed !important; color: #b42318 !important; border-color: #f3b4b4 !important; }
.st-key-chip_clear button:disabled { color: #94a3b8 !important; border-color: #dbe7f5 !important; }
.st-key-fixes button { border-radius: 999px !important; border: 1.5px solid #f3b4b4 !important; background: #fff !important;
    color: #b42318 !important; font-weight: 800 !important; }
.st-key-fixes button:hover { background: #fff1f1 !important; }
.st-key-chip_on_deals p, .st-key-chip_deals p { font-weight: 800 !important; color: #0b3f77 !important; white-space: nowrap; }

/* ---------- Turinys ---------- */
.info-box { background: #eaf3ff; color: #0b3f77; border: 1px solid #c9dff8; border-radius: 14px;
    padding: 18px 20px; margin-top: 14px; font-weight: 700; }
.warn-box { background: #fff7e6; color: #7a4b00; border: 1px solid #ffe1a8; border-radius: 14px;
    padding: 14px 18px; margin: 10px 0; font-weight: 700; }
.section-title { font-size: 21px; font-weight: 950; color: #071f3d; margin: 28px 0 4px 0; }
.section-sub { color: #5b6b82; font-size: 14px; margin: 0 0 12px 0; }

.kpi-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 14px; margin-top: 16px; }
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

/* Pasiūlymų kortelės */
.deal-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 20px 18px; margin-top: 14px; }
a.deal-card { position: relative; display: flex; flex-direction: column; text-decoration: none !important;
    background: #fff; border: 1px solid #dbe7f5; border-radius: 18px; padding: 20px 18px 14px 18px;
    box-shadow: 0 10px 28px rgba(8,44,84,0.07);
    transition: transform .12s ease, box-shadow .12s ease, border-color .12s ease; }
a.deal-card:hover { transform: translateY(-3px); box-shadow: 0 18px 36px rgba(8,44,84,0.14); border-color: #68bdff; }
a.deal-card.great { border: 2px solid #ff7a1a; }
a.deal-card.good { border: 2px solid #22c55e; }
.deal-badge { position: absolute; top: -12px; left: 16px; color: #fff; font-size: 12px; font-weight: 900;
    padding: 5px 11px; border-radius: 999px; }
.deal-badge.great { background: linear-gradient(135deg, #ff7a1a, #ff3d3d); box-shadow: 0 6px 14px rgba(255,90,40,0.35); }
.deal-badge.good { background: linear-gradient(135deg, #22c55e, #16a34a); box-shadow: 0 6px 14px rgba(22,163,74,0.3); }
.deal-top { display: flex; align-items: center; gap: 12px; }
.deal-flag { font-size: 30px; line-height: 1; }
.deal-city { color: #071f3d; font-size: 18px; font-weight: 950; line-height: 1.1; }
.deal-country { color: #5b6b82; font-size: 13px; font-weight: 700; }
.deal-route { color: #5b6b82; font-size: 12px; font-weight: 800; margin-top: 10px; letter-spacing: .03em; }
.deal-price { color: #0066ff; font-size: 32px; font-weight: 950; margin-top: 4px; line-height: 1; }
.deal-price span { font-size: 15px; color: #5b6b82; font-weight: 800; }
.deal-usual { color: #5b6b82; font-size: 13px; font-weight: 700; margin-top: 6px; }
.deal-usual s { color: #94a3b8; }
.deal-usual b { color: #16a34a; }
.deal-dates { color: #34435a; font-size: 14px; font-weight: 700; margin-top: 10px; }
.deal-tags { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }
.tag { background: #eef4fb; color: #34435a; border-radius: 999px; padding: 3px 10px; font-size: 12px; font-weight: 800; }
.tag-direct { background: #e3fbf1; color: #067a4f; }
.deal-cta { margin-top: auto; padding-top: 14px; }
.deal-cta div { background: #061b34; color: #fff; text-align: center; border-radius: 12px;
    padding: 10px 0; font-weight: 900; font-size: 14px; transition: background .12s ease; }
a.deal-card:hover .deal-cta div { background: linear-gradient(135deg, #1478ff, #0058e6); }

/* Kainų lygio juosta (Google Flights „Price insights“) */
.insight { background: #fff; border: 1px solid #dbe7f5; border-radius: 16px; padding: 18px 22px 14px 22px;
    box-shadow: 0 10px 28px rgba(8,44,84,0.06); margin-top: 16px; }
.insight-head { font-size: 17px; font-weight: 900; color: #071f3d; }
.insight-head span { padding: 3px 10px; border-radius: 999px; font-size: 14px; margin-left: 6px; }
.lvl-low { background: #e3fbf1; color: #067a4f; } .lvl-mid { background: #fff7e0; color: #8a5a00; }
.lvl-high { background: #ffe8e8; color: #b42318; }
.insight-text { color: #5b6b82; font-size: 14px; margin-top: 4px; }
.insight-bar { position: relative; height: 10px; border-radius: 999px; margin: 34px 0 8px 0;
    background: linear-gradient(90deg, #22c55e 0%, #22c55e 33%, #facc15 33%, #facc15 66%, #ef4444 66%, #ef4444 100%); }
.insight-dot { position: absolute; top: -7px; width: 24px; height: 24px; border-radius: 50%; background: #061b34;
    border: 4px solid #fff; box-shadow: 0 3px 10px rgba(0,0,0,0.25); transform: translateX(-50%); box-sizing: border-box; }
.insight-dot span { position: absolute; bottom: 24px; left: 50%; transform: translateX(-50%); white-space: nowrap;
    font-size: 12px; font-weight: 900; color: #061b34; }
.insight-scale { display: flex; justify-content: space-between; color: #5b6b82; font-size: 12px; font-weight: 700; }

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
def load_places() -> tuple[dict, dict]:
    """Kodas -> (pavadinimas, šalis, šalies kodas); „Miestas, Šalis (KOD)“ -> kodas."""
    places: dict[str, tuple[str, str, str]] = {}
    cities: dict[str, str] = {}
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
                cities[f"{name}, {countries.get(cc, cc)} ({p['code']})"] = p["code"]
    return places, dict(sorted(cities.items()))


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


# ---------- Būsenos sinchronizavimas (callback'ai) ----------
def _apply_preset():
    p = st.session_state.get("preset")
    if p:
        st.session_state["period"] = preset_range(p)


def _clear_preset():
    st.session_state["preset"] = None


def _view_changed():
    # Navigacija -> „Į“ laukelis
    if st.session_state["view"] == VIEW_ANY:
        st.session_state["dest_sb"] = ANYWHERE
    elif st.session_state.get("dest_sb") == ANYWHERE:
        st.session_state["dest_sb"] = None


def _dest_changed():
    # „Į“ laukelis -> navigacija (kaip Skyscanner: „Bet kur“ yra viena iš krypčių)
    if st.session_state.get("dest_sb") in (ANYWHERE, None):
        st.session_state["dest_sb"] = ANYWHERE
        st.session_state["view"] = VIEW_ANY
    else:
        st.session_state["view"] = VIEW_DEST


def _all_regions():
    st.session_state["regions"] = []


def _clear_filters():
    for k, v in FILTER_DEFAULTS.items():
        st.session_state[k] = list(v) if isinstance(v, list) else v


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
    df["trukme"] = pd.to_numeric(df["duration_to"], errors="coerce").fillna(
        pd.to_numeric(df["duration"], errors="coerce"))
    df = df.dropna(subset=["isv", "price"]).reset_index(drop=True)
    # Įprasta krypties kaina = visų rastų variantų mediana (kai variantų bent 3)
    grp = df.groupby(["origin", "destination"])["price"]
    df["iprasta"] = grp.transform("median")
    enough = grp.transform("count") >= 3
    df["nuolaida"] = (1 - df["price"] / df["iprasta"]).where(enough, 0).clip(lower=0).fillna(0)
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
    if f["max_hours"] < MAX_HOURS:
        out = out[out["trukme"].isna() | (out["trukme"] <= f["max_hours"] * 60)]
    if f["deals"]:
        out = out[out["nuolaida"] >= GREAT_DEAL]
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
        bar.progress(i / len(jobs), text=f"Ieškau: {o}, {month_label(m)}")
    bar.empty()
    return to_frame(rows, places), list(dict.fromkeys(errors))


# ============================================================
# HTML komponentai
# ============================================================
def section(title, sub=None):
    st.markdown(f'<div class="section-title">{esc(title)}</div>'
                + (f'<div class="section-sub">{esc(sub)}</div>' if sub else ""), unsafe_allow_html=True)


def box(text, kind="info"):
    st.markdown(f'<div class="{kind}-box">{text}</div>', unsafe_allow_html=True)


def kpis(items):
    cards = "".join(
        f'<div class="kpi-card"><div class="kpi-label">{esc(l)}</div>'
        f'<div class="kpi-value">{esc(v)}</div><div class="kpi-sub">{esc(s)}</div></div>'
        for l, v, s in items
    )
    st.markdown(f'<div class="kpi-row">{cards}</div>', unsafe_allow_html=True)


def deal_level(nuolaida) -> str:
    return "great" if nuolaida >= GREAT_DEAL else "good" if nuolaida >= GOOD_DEAL else ""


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
        lvl = deal_level(r["nuolaida"])
        badge, usual = "", ""
        if lvl:
            label = "🔥 Puiki kaina" if lvl == "great" else "👍 Gera kaina"
            badge = f'<div class="deal-badge {lvl}">{label} · −{r["nuolaida"]:.0%}</div>'
            usual = (f'<div class="deal-usual">Įprastai <s>{money(r["iprasta"], currency)}</s> · '
                     f'<b>sutaupote {money(r["iprasta"] - r["price"], currency)}</b></div>')
        title = f"{short_date(r['isv'])} {r['isv'].year}" if by_date else r["miestas"]
        price = f"{r['price']:,.0f}".replace(",", " ")
        cards.append(
            f'<a class="deal-card {lvl}" href="{esc(r["nuoroda"])}" target="_blank" rel="noopener">'
            f'{badge}<div class="deal-top"><div class="deal-flag">{flag(r["cc"])}</div><div>'
            f'<div class="deal-city">{esc(title)}</div>'
            f'<div class="deal-country">{esc(r["salis"])} · {esc(r["regionas"])}</div></div></div>'
            f'<div class="deal-route">{esc(r["origin"])} → {esc(r["destination"])}</div>'
            f'<div class="deal-price">{price} <span>{esc(currency.upper())}</span></div>{usual}'
            f'<div class="deal-dates">{dates}</div><div class="deal-tags">{"".join(tags)}</div>'
            f'<div class="deal-cta"><div>Tikrinti kainą ↗</div></div></a>'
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


def price_insight(df, currency):
    """Google Flights stiliaus juosta: ar dabartinė pigiausia kaina žema, įprasta ar aukšta."""
    daily = df.groupby(df["isv"].dt.normalize())["price"].min()
    if len(daily) < 5:
        return
    lo, hi = daily.quantile(0.25), daily.quantile(0.75)
    best, vmin, vmax = daily.min(), daily.min(), daily.max()
    pos = max(3, min(97, (best - vmin) / ((vmax - vmin) or 1) * 100))
    level, cls = (("žemos", "lvl-low") if best <= lo else ("įprastos", "lvl-mid") if best <= hi
                  else ("aukštos", "lvl-high"))
    st.markdown(
        f'<div class="insight"><div class="insight-head">Kainos šiuo metu <span class="{cls}">{level}</span></div>'
        f'<div class="insight-text">Įprasta kaina šia kryptimi: <b>{money(lo, currency)} – {money(hi, currency)}</b>. '
        f'Pigiausias rastas variantas – <b>{money(best, currency)}</b>.</div>'
        f'<div class="insight-bar"><div class="insight-dot" style="left:{pos:.0f}%">'
        f'<span>{money(best, currency)}</span></div></div>'
        f'<div class="insight-scale"><span>{money(vmin, currency)}</span><span>{money(vmax, currency)}</span></div></div>',
        unsafe_allow_html=True,
    )


def show_table(df, currency, one_way):
    price_col = f"Kaina ({currency.upper()})"
    cols = {"origin": "Iš", "miestas": "Kryptis", "salis": "Šalis", "regionas": "Regionas",
            "price": price_col, "nuolaida_pct": "Nuolaida", "isv": "Išvykimas"}
    if not one_way:
        cols |= {"gr": "Grįžimas", "dienos": "Dienų"}
    cols |= {"persedimai": "Persėdimai", "trukme_h": "Skrydis (val.)", "airline": "Aviakomp.",
             "nuoroda": "Patikrinti"}
    view = df.assign(trukme_h=(df["trukme"] / 60).round(1), nuolaida_pct=(df["nuolaida"] * 100).round(0))
    st.dataframe(
        view[list(cols)].rename(columns=cols), hide_index=True, width="stretch",
        column_config={
            "Išvykimas": st.column_config.DatetimeColumn(format="YYYY-MM-DD HH:mm"),
            "Grįžimas": st.column_config.DatetimeColumn(format="YYYY-MM-DD HH:mm"),
            price_col: st.column_config.NumberColumn(format="%.0f"),
            "Nuolaida": st.column_config.ProgressColumn(format="%.0f%%", min_value=0, max_value=60),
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
    d = df.groupby(df["isv"].dt.normalize())["price"].min().reset_index()
    d.columns = ["Data", "Kaina"]
    d = pd.DataFrame({"Data": pd.date_range(start, end, freq="D")}).merge(d, on="Data", how="left")
    first_wd = d["Data"].dt.to_period("M").dt.start_time.dt.weekday
    d["Mėnuo"] = d["Data"].dt.strftime("%Y-%m").map(month_label)
    d["Savaitė"] = (d["Data"].dt.day + first_wd - 1) // 7
    d["Diena"] = d["Data"].dt.weekday.map(lambda i: WEEKDAYS[i])
    d["Nr"] = d["Data"].dt.day
    d["Kainos tekstas"] = d["Kaina"].map(lambda v: f"{v:.0f}" if pd.notna(v) else "")
    lo, hi = d["Kaina"].min(), d["Kaina"].max()
    if pd.isna(lo):
        return
    color = alt.Color("Kaina:Q", scale=alt.Scale(domain=[lo, (lo + hi) / 2, hi],
                                                range=["#22c55e", "#facc15", "#ef4444"]),
                      legend=alt.Legend(title=f"Kaina, {currency.upper()}", orient="bottom",
                                        gradientLength=320, direction="horizontal"))
    charts = []
    for m in dict.fromkeys(d["Mėnuo"]):
        base = alt.Chart(d[d["Mėnuo"] == m]).encode(
            x=alt.X("Diena:N", sort=WEEKDAYS, title=None, scale=alt.Scale(domain=WEEKDAYS),
                    axis=alt.Axis(orient="top", labelAngle=0, ticks=False, domain=False,
                                  labelFontWeight="bold", labelColor="#5b6b82", labelPadding=6)),
            y=alt.Y("Savaitė:O", axis=None, scale=alt.Scale(domain=list(range(6)))),
        )
        bg = base.mark_rect(cornerRadius=8, color="#eef2f7", stroke="#ffffff", strokeWidth=3)
        fill = base.mark_rect(cornerRadius=8, stroke="#ffffff", strokeWidth=3).encode(
            color=color, tooltip=[alt.Tooltip("Data:T", format="%Y-%m-%d"), alt.Tooltip("Kaina:Q", format=".0f")]
        ).transform_filter("isValid(datum.Kaina)")
        nr = base.mark_text(dy=-10, fontSize=11, color="#34435a").encode(text="Nr:Q")
        price = base.mark_text(dy=8, fontSize=13, fontWeight="bold", color="#071f3d").encode(text="Kainos tekstas:N")
        charts.append(alt.layer(bg, fill, nr, price).properties(
            width=300, height=250,
            title=alt.TitleParams(m, fontSize=16, fontWeight="bold", color="#071f3d", anchor="start")))
    rows = [alt.hconcat(*charts[i:i + 3], spacing=28) for i in range(0, len(charts), 3)]
    st.altair_chart(alt.vconcat(*rows, spacing=24).resolve_scale(color="shared").configure_view(stroke=None))


# ============================================================
# Būsena
# ============================================================
places, cities = load_places()

for k, v in {**FILTER_DEFAULTS, "view": VIEW_ANY, "dest_sb": ANYWHERE, "preset": "3 mėn.",
             "period": preset_range("3 mėn."), "trip": "↔ Į abi puses", "sort": "cheap",
             "origins": ["Vilnius (VNO)"], "days": (3, 10), "regions": []}.items():
    st.session_state.setdefault(k, v)
ss = st.session_state

# ============================================================
# Soninis meniu – navigacija ir nustatymai
# ============================================================
with st.sidebar:
    st.markdown('<div class="brand"><div class="brand-icon">✈️</div><div>Pigūs skrydžiai</div></div>',
                unsafe_allow_html=True)
    st.radio("Vaizdas", [VIEW_ANY, VIEW_DEST], key="view", label_visibility="collapsed", on_change=_view_changed)
    st.markdown(
        '<div class="side-card"><div class="side-title">Kaip naudotis</div>'
        '1. Pasirinkite <b>iš kur</b> ir <b>kada</b>.<br>2. „Į kur“ laukelyje – <b>Bet kur</b> arba miestas.<br>'
        '3. Rezultatai atsinaujina <b>patys</b>.<br>4. Siaurinkite filtrais virš rezultatų.<br><br>'
        '🔥 <b>Puiki kaina</b> – bent 20 % pigiau nei įprastai šia kryptimi, 👍 <b>gera</b> – bent 10 %.</div>',
        unsafe_allow_html=True,
    )
    try:
        token = st.secrets.get("TRAVELPAYOUTS_TOKEN", "")
    except Exception:
        token = ""
    with st.expander("⚙️ Nustatymai"):
        currency = st.selectbox("Valiuta", ["eur", "usd", "pln"], format_func=str.upper)
        market = st.text_input("Rinka (market)", value="", help="Pvz. lt, pl, de. Tuščia – numatytoji.") or None
        if not token:
            token = st.text_input("Travelpayouts API raktas", type="password",
                                  help="Geriau įrašykite į Streamlit Secrets kaip TRAVELPAYOUTS_TOKEN")

view = ss["view"]
cur = currency

# ============================================================
# Hero + paieškos kortelė (Google Flights / Skyscanner)
# ============================================================
if view == VIEW_ANY:
    icon, title, text = ("🌍", "Kur skristi pigiausiai?",
                         "Rasime pigiausias kryptis visame pasaulyje arba pasirinktuose regionuose.")
else:
    icon, title, text = ("🎯", "Kada pigiausia skristi?",
                         "Kiekvienos dienos kaina kalendoriuje, kainų lygis ir geriausios datos.")
st.markdown(
    f'<div class="hero-card"><div class="hero-inner"><div class="hero-icon">{icon}</div><div>'
    f'<h1 class="hero-title">{esc(title)}</h1><div class="hero-text">{esc(text)}</div></div></div></div>',
    unsafe_allow_html=True,
)

with st.container(key="searchbar"):
    t1, t2 = st.columns([1.3, 3.7], vertical_alignment="center")
    t1.segmented_control("Kelionė", ["↔ Į abi puses", "→ Į vieną pusę"], key="trip",
                         label_visibility="collapsed")
    t2.pills("Greitas laikotarpis", PRESETS, key="preset", on_change=_apply_preset,
             label_visibility="collapsed")
    one_way = (ss["trip"] or "↔").startswith("→")

    c_from, c_to, c_when, c_len = st.columns([1.25, 1.55, 1.25, 1.1], vertical_alignment="bottom")
    origin_labels = c_from.multiselect("Iš kur", list(ORIGINS), key="origins", max_selections=3,
                                       placeholder="Pasirinkite oro uostą")
    origins = [ORIGINS[o] for o in origin_labels]
    dest_label = c_to.selectbox("Į kur", [ANYWHERE] + list(cities), key="dest_sb", on_change=_dest_changed,
                                placeholder="Bet kur arba miestas…")
    destination = cities.get(dest_label) if dest_label and dest_label != ANYWHERE else None
    period = c_when.date_input("Išvykimas nuo – iki", key="period", format="YYYY-MM-DD",
                               min_value=dt.date.today(), max_value=dt.date.today() + dt.timedelta(days=365),
                               on_change=_clear_preset)
    if isinstance(period, (tuple, list)) and len(period) == 2:
        start, end = period
    else:  # vartotojas dar renkasi antrą datą
        start = period[0] if isinstance(period, (tuple, list)) and period else dt.date.today()
        end = start + dt.timedelta(days=30)
    days = (1, 60)
    if not one_way:
        days = c_len.slider("Kelionės trukmė, dienos", 1, 30, key="days")
    else:
        c_len.markdown("")

    regions = []
    if view == VIEW_ANY:
        r0, r1 = st.columns([0.75, 6], vertical_alignment="center")
        r0.container(key="everywhere_on" if not ss["regions"] else "everywhere").button(
            "🌍 Visur", on_click=_all_regions, help="Rodyti visus regionus")
        regions = r1.pills("Regionai", REGIONS, selection_mode="multi", key="regions",
                           format_func=lambda r: f"{REGION_ICON[r]} {r}", label_visibility="collapsed") or []

if not token:
    box('🔑 Reikalingas Travelpayouts API raktas. Įrašykite jį į Streamlit Secrets kaip <b>TRAVELPAYOUTS_TOKEN</b> '
        'arba laikinai įklijuokite soniniame meniu → ⚙️ Nustatymai. Raktą gausite nemokamai: '
        'travelpayouts.com → Aviasales programa → Profile → API token.')
    st.stop()
if not origins:
    box("Pasirinkite bent vieną išvykimo oro uostą.")
    st.stop()
if view == VIEW_DEST and not destination:
    box("„Į kur“ laukelyje įrašykite miestą, pvz. <b>Barcelona</b>, arba pasirinkite <b>🌍 Bet kur</b>.")
    st.stop()

# ============================================================
# Automatinė paieška (kaip Google Flights – be „Ieškoti“ mygtuko)
# ============================================================
state_key = "res_any" if view == VIEW_ANY else "res_dest"
months = months_between(start, end)
direct = ss["f_stops"] == "direct"
params = (tuple(origins), destination, tuple(months), one_way, direct, currency, market)
res = ss.get(state_key)
if res is None or res["params"] != params:
    df_raw, errors = collect(token, origins, destination, months, one_way, direct, currency,
                             view == VIEW_ANY, market, places)
    res = ss[state_key] = {"params": params, "df": df_raw, "errors": errors}

for e in res["errors"]:
    box(f"⚠️ {esc(e)}", "warn")
raw = res["df"]

# ============================================================
# Filtrų juosta (Google Flights: mygtukai su iškylančiais langais)
# ============================================================
airline_opts = sorted(raw["airline"].dropna().unique()) if raw is not None and not raw.empty else []
ss["f_airlines"] = [a for a in ss["f_airlines"] if a in airline_opts]
active = {
    "stops": ss["f_stops"] != "any",
    "price": ss["f_price"] < MAX_PRICE,
    "airlines": bool(ss["f_airlines"]),
    "days": bool(ss["f_weekdays"]),
    "hours": ss["f_hours"] < MAX_HOURS,
    "deals": ss["f_deals"],
}
labels = {
    "stops": f"🔁 {STOPS[ss['f_stops']]}" if active["stops"] else "🔁 Persėdimai",
    "price": f"💶 iki {money(ss['f_price'], cur)}" if active["price"] else "💶 Kaina",
    "airlines": f"🛩️ Aviakompanijos ({len(ss['f_airlines'])})" if active["airlines"] else "🛩️ Aviakompanijos",
    "days": f"📆 {', '.join(ss['f_weekdays'])}" if active["days"] else "📆 Išvykimo dienos",
    "hours": f"⏱ iki {ss['f_hours']} val." if active["hours"] else "⏱ Skrydžio trukmė",
}

with st.container(key="filterbar"):
    cols = st.columns([1.1, 1.05, 1.3, 1.3, 1.25, 1.35, 0.85], vertical_alignment="center")

    def chip(i, name):
        box_ = cols[i].container(key=f"chip_{'on_' if active[name] else ''}{name}")
        return box_.popover(labels[name], width="stretch")

    with chip(0, "stops"):
        st.segmented_control("Persėdimai", list(STOPS), format_func=STOPS.get, key="f_stops")
        st.caption("„Tik tiesioginiai“ ieško tiesioginių skrydžių iš karto API lygiu.")
    with chip(1, "price"):
        st.slider(f"Maksimali kaina, {cur.upper()}", 20, MAX_PRICE, step=10, key="f_price")
    with chip(2, "airlines"):
        st.multiselect("Aviakompanijos", airline_opts, key="f_airlines", placeholder="Visos")
    with chip(3, "days"):
        st.pills("Išvykimo dienos", WEEKDAYS, selection_mode="multi", key="f_weekdays")
        st.caption("Pvz. Kt ir Pn – savaitgalio kelionėms.")
    with chip(4, "hours"):
        st.slider("Maks. skrydžio trukmė į ten, val.", 1, MAX_HOURS, key="f_hours")
    with cols[5].container(key=f"chip_{'on_' if active['deals'] else ''}deals"):
        st.toggle("🔥 Puikios kainos", key="f_deals")
    with cols[6].container(key="chip_clear"):
        st.button("✕ Išvalyti", on_click=_clear_filters, width="stretch", disabled=not any(active.values()))

flt = dict(max_price=ss["f_price"], start=start, end=end, one_way=one_way, days=days, regions=regions,
           stops=ss["f_stops"], weekdays=ss["f_weekdays"], airlines=ss["f_airlines"],
           max_hours=ss["f_hours"], deals=ss["f_deals"])
df = apply_filters(raw, flt)
if df.empty:
    box("Pagal pasirinktus filtrus nieko nerasta. Išjunkite vieną iš filtrų žemiau, praplėskite laikotarpį "
        "ar kelionės trukmę arba pasirinkite daugiau regionų.", "warn")
    names = {"stops": "🔁 Persėdimai", "price": "💶 Kaina", "airlines": "🛩️ Aviakompanijos",
             "days": "📆 Išvykimo dienos", "hours": "⏱ Skrydžio trukmė", "deals": "🔥 Puikios kainos"}
    keys = {"stops": "f_stops", "price": "f_price", "airlines": "f_airlines", "days": "f_weekdays",
            "hours": "f_hours", "deals": "f_deals"}
    on = [n for n, v in active.items() if v]
    if regions:
        on.append("regions")
    if on:
        with st.container(key="fixes"):
            fx = st.columns(len(on) + 1)
            for i, n in enumerate(on):
                if n == "regions":
                    fx[i].button("✕ 🌍 Regionai", on_click=_all_regions, key="fix_regions", width="stretch")
                else:
                    fx[i].button(f"✕ {names[n]}", key=f"fix_{n}", width="stretch",
                                 on_click=lambda k=keys[n]: ss.__setitem__(k, FILTER_DEFAULTS[k]))
    st.stop()

# ============================================================
# Rikiavimo skirtukai su kaina (Skyscanner)
# ============================================================
ordered = {k: sort_df(df, k) for k in SORTS}
if view == VIEW_ANY:
    ordered = {k: v.drop_duplicates("destination") for k, v in ordered.items()}
tab_info = {
    "cheap": money(ordered["cheap"].iloc[0]["price"], cur),
    "best": money(ordered["best"].iloc[0]["price"], cur),
    "fast": hours(ordered["fast"].iloc[0]["trukme"]) or money(ordered["fast"].iloc[0]["price"], cur),
}
st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
sort = st.segmented_control("Rikiuoti", list(SORTS), key="sort", label_visibility="collapsed",
                            format_func=lambda k: f"{SORTS[k]}  ·  {tab_info[k]}") or "cheap"
best = ordered[sort]
uniq = df.drop_duplicates(["origin", "destination", "isv", "gr"])
great = int((uniq["nuolaida"] >= GREAT_DEAL).sum())

if view == VIEW_ANY:
    cheapest = df.loc[df["price"].idxmin()]
    m_min = df.groupby("menuo")["price"].min()
    top_deal = df.loc[df["nuolaida"].idxmax()]
    kpis([
        ("Pigiausia kryptis", f"{flag(cheapest['cc'])} {cheapest['miestas']}", money(cheapest["price"], cur)),
        ("Rasta krypčių", str(best["destination"].nunique()), f"{best['salis'].nunique()} šalys"),
        ("Pigiausias mėnuo", month_label(m_min.idxmin()), f"nuo {money(m_min.min(), cur)}"),
        ("Didžiausia nuolaida", f"−{top_deal['nuolaida']:.0%}" if top_deal["nuolaida"] > 0 else "–",
         f"{top_deal['miestas']} · {great} puikios kainos"),
    ])
    if len(regions) != 1:
        section("Regionai", "Pigiausia kaina kiekviename regione")
        region_cards(df.sort_values("price").drop_duplicates("destination"), cur)
    section(f"Geriausi pasiūlymai · {SORTS[sort]}",
            "Paspauskite kortelę – atsidarys Aviasales su tikslia kaina")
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
        ("Puikios kainos", str(great), f"≥ {GREAT_DEAL:.0%} pigiau nei įprastai"),
    ])
    price_insight(df, cur)
    section("📅 Kainų kalendorius",
            "Pigiausia kaina kiekvieną išvykimo dieną: žalia – pigu, raudona – brangu, pilka – kainų nėra")
    price_calendar(df, cur, start, end)
    section(f"Geriausios datos · {SORTS[sort]}")
    deal_cards(best.drop_duplicates(["isv", "gr"]).head(8), cur, one_way, by_date=True)
    section("Pigiausia kaina pagal mėnesį")
    month_chart(df, cur)
    section("Visi variantai")
    show_table(best.drop_duplicates(["origin", "isv", "gr", "price"]).head(100), cur, one_way)
