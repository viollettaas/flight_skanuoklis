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
import json
import datetime as dt
import html

import altair as alt
import folium
from folium import plugins as folium_plugins
from streamlit_folium import st_folium
import io
import pathlib
import re
import zipfile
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
LT_COUNTRY = json.loads('{"AW":"Aruba","AF":"Afganistanas","AO":"Angola","AI":"Angilija","AX":"Alandai","AL":"Albanija","AD":"Andora","AE":"Jungtiniai Arabų Emyratai","AR":"Argentina","AM":"Armėnija","AS":"Amerikos Samoa","AQ":"Antarktida","TF":"Prancūzijos Pietų Sritys","AG":"Antigva ir Barbuda","AU":"Australija","AT":"Austrija","AZ":"Azerbaidžanas","BI":"Burundis","BE":"Belgija","BJ":"Beninas","BQ":"Bonairė, Sint Eustatijus ir Saba","BF":"Burkina Fasas","BD":"Bangladešas","BG":"Bulgarija","BH":"Bahreinas","BS":"Bahamos","BA":"Bosnija ir Hercegovina","BL":"San Bartelemis","BY":"Baltarusija","BZ":"Belizas","BM":"Bermuda","BO":"Bolivija","BR":"Brazilija","BB":"Barbadosas","BN":"Brunėjus","BT":"Butanas","BV":"Buvė sala","BW":"Botsvana","CF":"Centrinės Afrikos Respublika","CA":"Kanada","CC":"Kokosų (Kilingo) salos","CH":"Šveicarija","CL":"Čilė","CN":"Kinija","CI":"Dramblio Kaulo Krantas","CM":"Kamerūnas","CD":"Kongo Demokratinė Respublika","CG":"Kongas","CK":"Kuko salos","CO":"Kolumbija","KM":"Komorai","CV":"Žaliasis Kyšulys","CR":"Kosta Rika","CU":"Kuba","CW":"Kiurasao","CX":"Kalėdų sala","KY":"Kaimanų salos","CY":"Kipras","CZ":"Čekija","DE":"Vokietija","DJ":"Džibutis","DM":"Dominika","DK":"Danija","DO":"Dominikos Respublika","DZ":"Alžyras","EC":"Ekvadoras","EG":"Egiptas","ER":"Eritrėja","EH":"Vakarų Sachara","ES":"Ispanija","EE":"Estija","ET":"Etiopija","FI":"Suomija","FJ":"Fidžis","FK":"Folklando (Malvinų) salos","FR":"Prancūzija","FO":"Farerų salos","FM":"Mikronezija","GA":"Gabonas","GB":"Jungtinė Karalystė","GE":"Gruzija","GG":"Gernsis","GH":"Gana","GI":"Gibraltaras","GN":"Gvinėja","GP":"Gvadelupa","GM":"Gambija","GW":"Bisau Gvinėja","GQ":"Pusiaujo Gvinėja","GR":"Graikija","GD":"Grenada","GL":"Grenlandija","GT":"Gvatemala","GF":"Prancūzijos Gviana","GU":"Guamas","GY":"Gajana","HK":"Honkongas","HM":"Herdo ir Makdonaldo salos","HN":"Hondūras","HR":"Kroatija","HT":"Haitis","HU":"Vengrija","ID":"Indonezija","IM":"Meno sala","IN":"Indija","IO":"Indijos Vandenyno Britų sritis","IE":"Airija","IR":"Iranas","IQ":"Irakas","IS":"Islandija","IL":"Izraelis","IT":"Italija","JM":"Jamaika","JE":"Džersis","JO":"Jordanija","JP":"Japonija","KZ":"Kazachstanas","KE":"Kenija","KG":"Kirgizija","KH":"Kambodža","KI":"Kiribatis","KN":"Sent Kitsas ir Nevis","KR":"Pietų Korėja","KW":"Kuveitas","LA":"Laosas","LB":"Libanas","LR":"Liberija","LY":"Libija","LC":"Sent Lusija","LI":"Lichtenšteinas","LK":"Šri Lanka","LS":"Lesotas","LT":"Lietuva","LU":"Liuksemburgas","LV":"Latvija","MO":"Makao","MF":"San Martenas (Prancūzijos dalis)","MA":"Marokas","MC":"Monakas","MD":"Moldova","MG":"Madagaskaras","MV":"Maldyvai","MX":"Meksika","MH":"Maršalo salos","MK":"Šiaurės Makedonija","ML":"Malis","MT":"Malta","MM":"Mianmaras","ME":"Juodkalnija","MN":"Mongolija","MP":"Marianos šiaurinės salos","MZ":"Mozambikas","MR":"Mauritanija","MS":"Montseratas","MQ":"Martinika","MU":"Mauricijus","MW":"Malavis","MY":"Malaizija","YT":"Majotas","NA":"Namibija","NC":"Naujoji Kaledonija","NE":"Nigeris","NF":"Norfolko sala","NG":"Nigerija","NI":"Nikaragva","NU":"Niujė","NL":"Nyderlandai","NO":"Norvegija","NP":"Nepalas","NR":"Nauru","NZ":"Naujoji Zelandija","OM":"Omanas","PK":"Pakistanas","PA":"Panama","PN":"Pitkernas","PE":"Peru","PH":"Filipinai","PW":"Palau","PG":"Papua Naujoji Gvinėja","PL":"Lenkija","PR":"Puerto Rikas","KP":"Šiaurės Korėja","PT":"Portugalija","PY":"Paragvajus","PS":"Palestina","PF":"Prancūzijos Polinezija","QA":"Kataras","RE":"Reunjonas","RO":"Rumunija","RU":"Rusija","RW":"Ruanda","SA":"Saudo Arabija","SD":"Sudanas","SN":"Senegalas","SG":"Singapūras","GS":"Pietų Džordžijos ir Pietų Sandvičo salos","SH":"Šv. Elenos, Dangun Žengimo ir Tristano da Kunjos salos","SJ":"Svalbardas ir Jan Majenas","SB":"Saliamono salos","SL":"Siera Leonė","SV":"Salvadoras","SM":"San Marinas","SO":"Somalis","PM":"Sen Pjeras ir Mikelonas","RS":"Serbija","SS":"Pietų Sudanas","ST":"San Tomė ir Prinsipė","SR":"Surinamas","SK":"Slovakija","SI":"Slovėnija","SE":"Švedija","SZ":"Esvatinis","SX":"Sint Martenas","SC":"Seišeliai","SY":"Sirija","TC":"Terkso ir Kaikoso salos","TD":"Čadas","TG":"Togas","TH":"Tailandas","TJ":"Tadžikija","TK":"Tokelau","TM":"Turkmėnija","TL":"Rytų Timoras","TO":"Tonga","TT":"Trinidadas ir Tobagas","TN":"Tunisas","TR":"Turkija","TV":"Tuvalu","TW":"Taivanas","TZ":"Tanzanija","UG":"Uganda","UA":"Ukraina","UM":"Jungtinių Valstijų Mažosios Tolimosios Salos","UY":"Urugvajus","US":"JAV","UZ":"Uzbekija","VA":"Vatikanas","VC":"Sent Vinsentas ir Grenadinai","VE":"Venesuela","VG":"Mergelių salos (Britų)","VI":"Mergelių salos (JAV)","VN":"Vietnamas","VU":"Vanuatu","WF":"Volisas ir Futūna","WS":"Samoa","YE":"Jemenas","ZA":"Pietų Afrika","ZM":"Zambija","ZW":"Zimbabvė","XK":"Kosovas"}')

REGION_OF = {cc: reg for reg, codes in REGION_CODES.items() for cc in codes.split()}
REGIONS = list(REGION_CODES)
REGION_ICON = {"Europa": "🏰", "Artimieji Rytai": "🕌", "Vidurinė Azija": "🐪", "Azija": "🏯",
               "Afrika": "🦁", "Šiaurės Amerika": "🗽", "Pietų Amerika": "🌴", "Okeanija": "🏝️"}

ENABLE_OMIO = False    # Omio traukiniai / autobusai – išjungta
ENABLE_IGNAV = False   # Ignav tikros kainos – išjungta

ANYWHERE = "🌍  Bet kur"
VIEW_COUNTRY = "🏳️  Šalis"
VIEW_ANY = "🌍  Bet kur pigiausiai"
VIEW_DEST = "🎯  Konkreti kryptis"
SORTS = {"cheap": "💰 Pigiausi", "pop": "📈 Populiarūs", "best": "⭐ Geriausi", "fast": "⚡ Greičiausi"}
STOPS = {"any": "Bet kiek", "one": "Iki 1", "direct": "Tik tiesioginiai"}
PRESETS = ["Šį mėnesį", "Kitą mėnesį", "3 mėn.", "6 mėn.", "Vasarą", "Visus metus"]
GREAT_DEAL, GOOD_DEAL = 0.20, 0.10   # nuolaida nuo įprastos krypties kainos
MAX_HOURS = 40
MAX_PRICE = 2000

FILTER_DEFAULTS = {"f_stops": "any", "f_price": MAX_PRICE, "f_airlines": [], "f_weekdays": [],
                   "f_hours": MAX_HOURS, "f_deals": False}

st.set_page_config(page_title="Pigūs skrydžiai", page_icon="✈️", layout="wide",
                   initial_sidebar_state="collapsed")

# ============================================================
# CSS (spalvos ir sidebar kaip Rinkos pulse)
# ============================================================
CSS = """
<style>
:root, html, body, .stApp { color-scheme: light !important; }
.stApp { background: #f4f7fb !important; color: #071f3d !important; }
.stApp [data-testid="stWidgetLabel"] p, .stApp [data-testid="stMarkdownContainer"] p,
.stApp [data-testid="stCaptionContainer"], .stApp label, .stApp .stMarkdown { color: #071f3d; }
/* Išskleidžiami sąrašai, kalendorius ir iškylantys langai – visada balti su tamsiu tekstu */
div[data-baseweb="popover"], div[data-baseweb="popover"] > div, div[data-baseweb="menu"],
div[data-baseweb="popover"] ul, div[data-baseweb="popover"] [role="listbox"],
[data-testid="stPopoverBody"], [data-testid="stSelectboxVirtualDropdown"] {
    background: #ffffff !important; color: #071f3d !important; }
div[data-baseweb="popover"] li, div[data-baseweb="popover"] [role="option"],
div[data-baseweb="popover"] [role="option"] *, [data-testid="stPopoverBody"] p,
[data-testid="stPopoverBody"] label, [data-testid="stPopoverBody"] span { color: #071f3d !important; }
div[data-baseweb="popover"] [role="option"]:hover, div[data-baseweb="popover"] [aria-selected="true"] {
    background: #eaf3ff !important; }
div[data-baseweb="calendar"], div[data-baseweb="calendar"] * { background-color: #ffffff; color: #071f3d !important; }
div[data-baseweb="calendar"] [aria-selected="true"], div[data-baseweb="calendar"] [aria-selected="true"] * {
    background-color: #1478ff !important; color: #ffffff !important; }
.stApp div[data-baseweb="select"] > div, .stApp div[data-baseweb="input"], .stApp input {
    background: #f6f9fd !important; color: #071f3d !important; -webkit-text-fill-color: #071f3d !important; }
.stApp div[data-baseweb="select"] span, .stApp div[data-baseweb="select"] div { color: #071f3d; }
.stApp div[data-baseweb="tag"] { background: #1478ff !important; }
.stApp div[data-baseweb="tag"] span { color: #fff !important; }

/* --- Tamsios telefono temos apsauga (jei nėra .streamlit/config.toml) --- */
html, body { background: #f4f7fb !important; color: #071f3d !important; }
header[data-testid="stHeader"], [data-testid="stToolbar"] { background: #f4f7fb !important; }
header[data-testid="stHeader"] * { color: #071f3d !important; }
[role="listbox"], [data-testid="stSelectboxVirtualDropdown"], [data-testid="stMultiSelectVirtualDropdown"] {
    background: #ffffff !important; }
[role="listbox"] [role="option"], [role="listbox"] [role="option"] *, [role="listbox"] li, [role="listbox"] li * {
    color: #071f3d !important; }
[role="listbox"] [role="option"]:hover, [role="listbox"] [role="option"][aria-selected="true"] { background: #eaf3ff !important; }
.stApp div[data-baseweb="select"] > div { background: #f6f9fd !important; }
.stApp div[data-baseweb="select"] > div div, .stApp div[data-baseweb="select"] > div span { background-color: transparent !important; }
.stApp div[data-baseweb="select"] svg { color: #5b6b82 !important; fill: #5b6b82 !important; }
.stApp [data-testid="stDateInput"] div[data-baseweb], .stApp [data-testid="stDateInput"] div[data-baseweb] > div {
    background: #f6f9fd !important; }
.stApp [data-testid="stDateInput"] svg { color: #5b6b82 !important; }
.stApp [data-testid="stDateInputField"] { background: #f6f9fd !important; color: #071f3d !important;
    border: 1.5px solid #dbe7f5 !important; border-radius: 12px !important; }
.stApp [data-testid="stDateInputField"] * { color: #071f3d !important; }
.stApp div[data-baseweb="select"] > div > div:last-child { background: transparent !important; }
.stApp [data-testid="stSlider"] [role="slider"] { background: #1478ff !important; box-shadow: none !important; }
.stApp [data-testid="stSliderThumbValue"] { color: #1478ff !important; }
.stApp [data-testid="stPopoverBody"], .stApp [data-testid="stPopoverBody"] * { color: #071f3d; }
[data-testid="stPopoverBody"] { background: #ffffff !important; }
.tag-wx { background: #fff7e0 !important; color: #8a5a00 !important; }
.tag-pop { background: #eef0ff !important; color: #3b3fbf !important; }
.tag-g { background: #e8f0fe !important; color: #1a73e8 !important; }
.block-container { padding-top: 3.2rem; padding-left: 2rem; padding-right: 2rem; max-width: 100% !important; }

/* ---------- Soninio meniu nėra ---------- */
section[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="stSidebarCollapseButton"] { display: none !important; }

/* ---------- Viršutinė juosta ---------- */
.st-key-topbar { background: radial-gradient(circle at top left, #0c356b 0%, #061d3a 45%, #03162d 100%);
    border-radius: 18px; padding: 10px 18px; margin-bottom: 14px; box-shadow: 0 10px 28px rgba(8,44,84,0.18); }
.st-key-topbar .brand { margin: 0; font-size: 22px; }
.st-key-topbar button { background: rgba(255,255,255,0.08) !important; border: 1px solid rgba(157,190,230,0.35) !important;
    color: #fff !important; border-radius: 999px !important; font-weight: 800 !important; }
.st-key-topbar button * { color: #fff !important; }
.st-key-topbar button:hover { background: rgba(255,255,255,0.16) !important; }

/* ---------- (senas soninis meniu – nebenaudojamas) ---------- */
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
    background: linear-gradient(135deg, #1478ff 0%, #0c4fb8 45%, #0c356b 100%);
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
.st-key-trip button, .st-key-preset button, .st-key-regions button, .st-key-sort button, .st-key-map_scope button,
.st-key-map_lbl button,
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
.st-key-map_lbl button:is([aria-checked="true"],[aria-pressed="true"],[data-selected="true"]),
.st-key-map_scope button:is([aria-checked="true"],[aria-pressed="true"],[data-selected="true"]) {
    background: #061b34 !important; border-color: #061b34 !important; color: #fff !important; }
.st-key-map_scope button:is([aria-checked="true"],[aria-pressed="true"],[data-selected="true"]) * { color: #fff !important; }
.st-key-map_lbl button:is([aria-checked="true"],[aria-pressed="true"],[data-selected="true"]) * { color: #fff !important; }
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

/* Žemėlapis */
.st-key-map [data-testid="stVegaLiteChart"], .st-key-map { border-radius: 18px; overflow: hidden; border: 1px solid #dbe7f5;
    box-shadow: 0 10px 28px rgba(8,44,84,0.08); }
.map-legend { display: flex; flex-wrap: wrap; gap: 14px; color: #34435a; font-size: 13px; font-weight: 700; margin: 0 0 10px 0; }
.map-legend i { display: inline-block; width: 12px; height: 12px; border-radius: 50%; margin-right: 6px; vertical-align: -1px;
    border: 2px solid #fff; box-shadow: 0 0 0 1px #cbd5e1; }

[data-testid="stDataFrame"] { border: 1px solid #dbe7f5; border-radius: 14px; overflow: hidden;
    box-shadow: 0 10px 28px rgba(8,44,84,0.06); background: #fff; }
[data-testid="stVegaLiteChart"], [data-testid="stArrowVegaLiteChart"] {
    background: #fff; border: 1px solid #dbe7f5; border-radius: 16px; padding: 14px;
    box-shadow: 0 10px 28px rgba(8,44,84,0.06);
}

.st-key-city_pick button { border-radius: 999px !important; border: 1.5px solid #dbe7f5 !important; background: #fff !important;
    color: #0b3f77 !important; font-weight: 800 !important; }
.st-key-city_pick button:hover { border-color: #1478ff !important; background: #f2f8ff !important; }
[class*="st-key-everywhere"] button { white-space: nowrap; }

/* ================= TELEFONAS ================= */
@media (max-width: 700px) {
    .block-container { padding: 3rem 0.7rem 2rem 0.7rem !important; }
    .st-key-topbar { padding: 8px 10px; border-radius: 14px; }
    .st-key-topbar [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; gap: 6px !important; }
    .st-key-topbar [data-testid="stColumn"]:first-child { flex: 1 0 100% !important; width: 100% !important; }
    .st-key-topbar [data-testid="stColumn"]:not(:first-child) { flex: 1 1 40% !important; width: auto !important; min-width: 0 !important; }
    .st-key-topbar .brand { font-size: 18px; }
    .brand-icon { width: 32px; height: 32px; font-size: 17px; }
    .hero-card { padding: 16px 16px 14px 16px; border-radius: 18px 18px 0 0; }
    .hero-icon { width: 40px; height: 40px; font-size: 21px; border-radius: 12px; }
    .hero-title, h1.hero-title, .hero-title * { font-size: 21px !important; }
    .hero-text { font-size: 13px; }
    .st-key-searchbar { padding: 12px 12px 14px 12px; border-radius: 0 0 18px 18px; }
    .st-key-preset button, .st-key-regions button, .st-key-trip button, .st-key-city_pick button {
        min-height: 32px !important; padding: 0 10px !important; font-size: 13px !important; }
    /* mygtukų grupės telefone keliasi į kitą eilutę, o ne nusikerpa */
    .st-key-preset [data-testid="stButtonGroup"] > div, .st-key-regions [data-testid="stButtonGroup"] > div,
    .st-key-city_pick [data-testid="stButtonGroup"] > div, .st-key-f_weekdays [data-testid="stButtonGroup"] > div {
        flex-wrap: wrap !important; overflow: visible !important; row-gap: 6px; }

    /* Filtrai – viena slenkama eilutė, kaip Google Flights programėlėje */
    .st-key-filterbar { padding: 8px; border-radius: 14px; }
    .st-key-filterbar [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; overflow-x: auto; gap: 8px !important;
        padding-bottom: 4px; scrollbar-width: none; }
    .st-key-filterbar [data-testid="stHorizontalBlock"]::-webkit-scrollbar { display: none; }
    .st-key-filterbar [data-testid="stColumn"] { flex: 0 0 auto !important; width: auto !important; min-width: max-content !important; }

    .st-key-sort [data-testid="stButtonGroup"] > div { flex-wrap: wrap !important; width: 100%; gap: 6px !important; }
    .st-key-sort button { flex: 1 1 45% !important; min-width: 0 !important; min-height: 44px !important; padding: 4px 8px !important;
        font-size: 13px !important; white-space: normal !important; line-height: 1.2 !important;
        word-break: keep-all !important; overflow-wrap: normal !important; }
    .st-key-sort button p { white-space: normal !important; overflow: visible !important; text-overflow: clip !important; }

    .section-title { font-size: 18px; margin-top: 22px; }
    .section-sub { font-size: 13px; }
    .kpi-row { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
    .kpi-card { padding: 12px 12px; border-radius: 14px; }
    .kpi-label { font-size: 10px; }
    .kpi-value { font-size: 18px; }
    .kpi-sub { font-size: 12px; }
    .region-row { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
    .region-price { font-size: 19px; }
    .deal-grid { grid-template-columns: 1fr; gap: 18px; }
    a.deal-card { padding: 18px 14px 12px 14px; }
    .deal-price { font-size: 28px; }
    .map-legend { font-size: 12px; gap: 8px; }
    .insight { padding: 14px; }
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


def _mk_link(o, d, dep, ret):
    """Aviasales paieškos nuoroda, kai API jos negrąžina."""
    try:
        s_ = f"/search/{o}{pd.to_datetime(dep):%d%m}{d}"
        if ret:
            s_ += f"{pd.to_datetime(ret):%d%m}"
        return s_ + "1"
    except Exception:
        return None


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_latest(token, origin, one_way, currency, market) -> list[dict]:
    """Naujausios rastos kainos iš šio miesto per metus (/aviasales/v3/get_latest_prices) – daugiau krypčių."""
    params = {"origin": origin, "period_type": "year", "one_way": str(one_way).lower(), "currency": currency,
              "limit": 1000, "page": 1, "sorting": "price", "show_to_affiliates": "false"}
    if market:
        params["market"] = market
    out = []
    for r in _get("/aviasales/v3/get_latest_prices", params, token).get("data") or []:
        if str(r.get("trip_class", 0)) not in ("0", "None"):
            continue
        dep, ret = r.get("depart_date"), (None if one_way else r.get("return_date"))
        if not one_way and not ret:
            continue
        o, d = r.get("origin") or origin, r.get("destination")
        out.append({"origin": o, "destination": d, "price": r.get("value"), "departure_at": dep, "return_at": ret,
                    "transfers": r.get("number_of_changes"), "duration": r.get("duration"), "airline": None,
                    "link": _mk_link(o, d, dep, ret)})
    return out


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def fetch_popular(token, origin, currency) -> list[dict]:
    """Populiariausios kryptys iš miesto (/v1/city-directions), surikiuotos pagal populiarumą."""
    data = _get("/v1/city-directions", {"origin": origin, "currency": currency}, token).get("data") or {}
    out = []
    for rank, (d, r) in enumerate(data.items(), 1):
        dep, ret = r.get("departure_at"), r.get("return_at")
        out.append({"origin": r.get("origin") or origin, "destination": r.get("destination") or d,
                    "price": r.get("price"), "departure_at": dep, "return_at": ret,
                    "transfers": r.get("transfers"), "airline": r.get("airline"), "pop_rank": rank,
                    "link": _mk_link(origin, r.get("destination") or d, dep, ret)})
    return out


def popular_codes(token, origins, currency) -> list[str]:
    best: dict[str, int] = {}
    for o in origins:
        try:
            for r in fetch_popular(token, o, currency):
                best[r["destination"]] = min(best.get(r["destination"], 10 ** 6), r["pop_rank"])
        except ApiError:
            continue
    return [c for c, _ in sorted(best.items(), key=lambda kv: kv[1])]


@st.cache_data(ttl=7 * 24 * 3600, show_spinner=False)
def load_places() -> tuple[dict, dict, dict]:
    """Kodas -> (pavadinimas, šalis, šalies kodas, platuma, ilguma); „Miestas, Šalis (KOD)“ -> kodas."""
    places: dict[str, tuple] = {}
    cities: dict[str, str] = {}
    try:
        countries_en = {c["code"]: c.get("name") or c["code"]
                        for c in requests.get(f"{API}/data/en/countries.json", timeout=25).json()}
        countries = {cc: LT_COUNTRY.get(cc, en) for cc, en in countries_en.items()}
        airports_js = requests.get(f"{API}/data/en/airports.json", timeout=25).json()
        cities_js = requests.get(f"{API}/data/en/cities.json", timeout=25).json()
    except (requests.RequestException, ValueError, KeyError):
        return places, cities, {}
    for kind, items in (("airports", airports_js), ("cities", cities_js)):  # miestai perrašo oro uostus
        for p in items:
            name = p.get("name") or (p.get("name_translations") or {}).get("en")
            if not name or not p.get("code"):
                continue
            cc = p.get("country_code") or ""
            co = p.get("coordinates") or {}
            places[p["code"]] = (name, countries.get(cc, cc), cc, co.get("lat"), co.get("lon"))
            if kind == "cities" and p.get("has_flightable_airport", True):
                cities[f"{name}, {countries.get(cc, cc)} ({p['code']})"] = p["code"]
    by_cc = {}
    for code, (name, country, cc, *_rest) in places.items():
        if cc and country:
            by_cc[cc] = country
    flightable = {places[c][2] for c in cities.values() if c in places}
    # Pavadinimas pirmas – tada įvedus „Spain“ pirmiausia pasiūloma visa šalis, o ne „Madrid, Spain“
    def _lbl(cc):
        lt, en = by_cc[cc], countries_en.get(cc, "")
        return f"{lt} ({en}) · visa šalis {flag(cc)}" if en and en != lt else f"{lt} · visa šalis {flag(cc)}"
    country_opts = {_lbl(cc): cc for cc in flightable if cc in by_cc}
    return places, dict(sorted(cities.items())), dict(sorted(country_opts.items()))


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


def _dest_changed():
    # Tuščias „Į kur“ = „Bet kur“ (kaip Skyscanner: „Bet kur“ yra viena iš krypčių)
    st.session_state.pop("back_country", None)
    if st.session_state.get("dest_sb") is None:
        st.session_state["dest_sb"] = ANYWHERE


def _go_anywhere():
    st.session_state["dest_sb"] = ANYWHERE


def _open_city():
    code = st.session_state.get("city_pick")
    if code and code in city_label:
        st.session_state["back_country"] = st.session_state.get("dest_sb")
        st.session_state["dest_sb"] = city_label[code]
    st.session_state["city_pick"] = None


def _back_to_country():
    st.session_state["dest_sb"] = st.session_state.pop("back_country", ANYWHERE)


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
    for col in ("return_at", "airline", "transfers", "link", "duration", "duration_to", "saltinis"):
        if col not in df:
            df[col] = None
    # Šaltiniai grąžina skirtingus datos formatus („2027-01-16“ ir „2027-01-16T08:00:00+02:00“) – priimam abu
    df["isv"] = pd.to_datetime(df["departure_at"], errors="coerce", utc=True, format="ISO8601").dt.tz_convert(None)
    df["gr"] = pd.to_datetime(df["return_at"], errors="coerce", utc=True, format="ISO8601").dt.tz_convert(None)
    df["dienos"] = (df["gr"].dt.normalize() - df["isv"].dt.normalize()).dt.days
    meta = df["destination"].map(lambda c: places.get(c, (c, "", "", None, None)))
    df["miestas"] = meta.str[0]
    df["salis"] = meta.str[1]
    df["cc"] = meta.str[2]
    df["lat"] = pd.to_numeric(meta.str[3], errors="coerce")
    df["lon"] = pd.to_numeric(meta.str[4], errors="coerce")
    df["regionas"] = df["cc"].map(lambda c: REGION_OF.get(c, "Kita"))
    df["menuo"] = df["isv"].dt.strftime("%Y-%m")
    df["nuoroda"] = df["link"].map(lambda l: SITE + l if isinstance(l, str) and l.startswith("/") else l)
    df["saltinis"] = df["saltinis"].fillna("Aviasales")
    df["persedimai"] = pd.to_numeric(df["transfers"], errors="coerce").fillna(0).astype(int)
    df["trukme"] = pd.to_numeric(df["duration_to"], errors="coerce").fillna(
        pd.to_numeric(df["duration"], errors="coerce"))
    df = df.dropna(subset=["isv", "price"])
    # Populiarumas: oficialus reitingas (jei yra), kitaip – kiek kartų kryptis rasta talpykloje
    if "pop_rank" not in df:
        df["pop_rank"] = None
    df["pop_rank"] = pd.to_numeric(df["pop_rank"], errors="coerce")
    df["pop_rank"] = df.groupby("destination")["pop_rank"].transform("min")
    seen = df.groupby("destination")["price"].transform("count")
    df["pop_score"] = df["pop_rank"].fillna(1000 - seen.clip(upper=900))
    df = (df.sort_values("price").drop_duplicates(["origin", "destination", "departure_at", "return_at"])
          .reset_index(drop=True))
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
    if how == "pop":
        return df.sort_values(["pop_score", "price"])
    if how == "best":
        return df.sort_values(["balas", "price"])
    return df.sort_values(["price", "trukme"], na_position="last")


def collect(token, origins, destination, months, one_way, direct, currency, unique, market, places,
            gkey=None, gmonth="0", gdur="2"):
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
    if unique:   # „Bet kur“ / šalis – papildomi šaltiniai, kad rastų daugiau krypčių
        for o in origins:
            for fn in (lambda: fetch_latest(token, o, one_way, currency, market),
                       lambda: fetch_popular(token, o, currency)):
                try:
                    extra = fn()
                    if one_way:
                        extra = [dict(r, return_at=None) for r in extra]
                    if direct:
                        extra = [r for r in extra if not r.get("transfers")]
                    rows += extra
                except ApiError:
                    pass
    if gkey:     # Google Flights – papildomos kryptys ir datos, kurių nėra Aviasales talpykloje
        _, c2a = load_airports()
        bar.progress(1.0, text="Tikrinu Google Flights…")
        for o in origins:
            try:
                if unique:
                    rows += google_explore(gkey, o, None, one_way, direct, currency, gmonth, gdur)
                elif destination:
                    have = sum(1 for r in rows if r.get("destination") == destination and r.get("origin") == o)
                    if have < 5:   # taupom 250 paieškų: krypčiai kreipiamės tik kai Aviasales randa mažai
                        rows += google_explore(gkey, o, c2a.get(destination, destination), one_way, direct,
                                               currency, gmonth, gdur)
            except ApiError as e:
                errors.append(str(e))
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


def deal_cards(df, currency, one_way, by_date=False, home=None, omio=None, wx=None):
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
        if r.get("saltinis") == "Google":
            tags.append('<span class="tag tag-g">G Google Flights</span>')
        if wx is not None:
            w = wx.get((r["destination"], r["menuo"]))
            if w:
                tags.append(f'<span class="tag tag-wx">{w[0]} {w[1]:.0f}° · 🌧 {w[2]} d.</span>')
        if pd.notna(r.get("pop_rank")) and r["pop_rank"] <= 30 and not by_date:
            tags.append(f'<span class="tag tag-pop">📈 Populiari #{int(r["pop_rank"])}</span>')
        if home and omio is not None and r["origin"] != home:
            g = omio_price(omio, places.get(home, ("",))[0], places.get(r["origin"], ("",))[0])
            if g is not None:
                tags.append(f'<span class="tag" style="background:#f3e8ff;color:#6b21a8">'
                            f'🚌 + {g["nuo"]:.0f} {esc(g["valiuta"])} iki {esc(g["i"])}</span>')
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
            f'<div class="deal-cta"><div>{"Žiūrėti Google Flights ↗" if r.get("saltinis") == "Google" else "Tikrinti kainą ↗"}</div></div></a>'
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


def city_chart(best, currency):
    d = best.sort_values("price").head(20)[["miestas", "price", "nuolaida"]].copy()
    d["spalva"] = d["nuolaida"].map(lambda n: LEVEL_COLOR[deal_level(n)])
    d["zyme"] = d["price"].map(lambda v: f"{v:,.0f}".replace(",", " "))
    base = alt.Chart(d).encode(y=alt.Y("miestas:N", sort=list(d["miestas"]), title=None,
                                       axis=alt.Axis(labelFontWeight="bold", labelColor="#071f3d", labelLimit=140)))
    xmax = float(d["price"].max()) * 1.18
    bars = base.mark_bar(cornerRadiusTopRight=8, cornerRadiusBottomRight=8).encode(
        x=alt.X("price:Q", title=None, scale=alt.Scale(domain=[0, xmax]), axis=alt.Axis(labels=False, ticks=False,
                                                                                         grid=False, domain=False)),
        color=alt.Color("spalva:N", scale=None),
        tooltip=[alt.Tooltip("miestas:N", title="Miestas"), alt.Tooltip("price:Q", title="Kaina", format=".0f")])
    text = base.mark_text(align="left", dx=6, fontWeight="bold", fontSize=13, color="#071f3d").encode(
        x="price:Q", text="zyme:N")
    st.altair_chart((bars + text).properties(height=alt.Step(36)).configure_view(stroke=None)
                    .configure_scale(bandPaddingInner=0.25), width="stretch")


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
    color = alt.Color("Kaina:Q", legend=None, scale=alt.Scale(domain=[lo, (lo + hi) / 2, hi],
                                                             range=["#22c55e", "#facc15", "#ef4444"]))
    months_ = list(dict.fromkeys(d["Mėnuo"]))
    for i in range(0, len(months_), 3):
        cols = st.columns(3)
        for col, m in zip(cols, months_[i:i + 3]):
            base = alt.Chart(d[d["Mėnuo"] == m]).encode(
                x=alt.X("Diena:N", sort=WEEKDAYS, title=None, scale=alt.Scale(domain=WEEKDAYS),
                        axis=alt.Axis(orient="top", labelAngle=0, ticks=False, domain=False,
                                      labelFontWeight="bold", labelColor="#5b6b82", labelPadding=4)),
                y=alt.Y("Savaitė:O", axis=None, scale=alt.Scale(domain=list(range(6)))),
            )
            bg = base.mark_rect(cornerRadius=7, color="#eef2f7", stroke="#ffffff", strokeWidth=3)
            fill = base.mark_rect(cornerRadius=7, stroke="#ffffff", strokeWidth=3).encode(
                color=color, tooltip=[alt.Tooltip("Data:T", format="%Y-%m-%d"), alt.Tooltip("Kaina:Q", format=".0f")]
            ).transform_filter("isValid(datum.Kaina)")
            nr = base.mark_text(dy=-9, fontSize=10, color="#34435a").encode(text="Nr:Q")
            price = base.mark_text(dy=7, fontSize=12, fontWeight="bold", color="#071f3d").encode(text="Kainos tekstas:N")
            chart = alt.layer(bg, fill, nr, price).properties(
                width="container", height=230,
                title=alt.TitleParams(m, fontSize=15, fontWeight="bold", color="#071f3d", anchor="start"),
            ).configure_view(stroke=None)
            with col:
                st.altair_chart(chart, width="stretch")
    st.markdown(
        f'<div class="map-legend" style="margin-top:4px"><span>Pigu</span>'
        f'<span style="display:inline-block;width:180px;height:10px;border-radius:999px;'
        f'background:linear-gradient(90deg,#22c55e,#facc15,#ef4444)"></span><span>Brangu</span>'
        f'<span style="color:#5b6b82">{lo:.0f} – {hi:.0f} {esc(currency.upper())}</span></div>',
        unsafe_allow_html=True)


LEVEL_COLOR = {"great": "#ff6a1a", "good": "#16a34a", "": "#1478ff"}
WORLD_URLS = ["https://cdn.jsdelivr.net/npm/world-atlas@2/countries-110m.json",
              "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/world-110m.json"]
STAR = "M0,-1L0.29,-0.4L0.95,-0.31L0.47,0.15L0.59,0.81L0,0.5L-0.59,0.81L-0.47,0.15L-0.95,-0.31L-0.29,-0.4Z"


@st.cache_data(ttl=30 * 24 * 3600, show_spinner=False)
def load_world():
    """Šalių kontūrai: parsiunčia serveris ir įdeda tiesiai į grafiką (naršyklei nieko siųstis nereikia)."""
    for u in WORLD_URLS:
        try:
            r = requests.get(u, timeout=20)
            r.raise_for_status()
            js = r.json()
            if "countries" in (js.get("objects") or {}):
                return js
        except Exception:
            continue
    local = pathlib.Path(__file__).parent / "static" / "topojson" / "world_110m.json"
    if local.exists():
        return json.loads(local.read_text(encoding="utf-8"))
    return None


def price_map(best, currency, max_labels=30, ground=None, focus_points=False):
    """Ryanair / Skyscanner stiliaus kainų žemėlapis (Leaflet): priartinama pirštais / pele,
    galima pasirinkti, kurių kainų žymes rodyti. Grąžina paspaustos krypties kodą arba None."""
    pts = best.dropna(subset=["lat", "lon"]).copy()
    if pts.empty:
        box("Šioms kryptims neturime koordinačių, todėl žemėlapio parodyti negalime.")
        return None
    sym = "€" if currency == "eur" else currency.upper()
    pts["lvl"] = pts["nuolaida"].map(lambda n: deal_level(n) or "normal")
    pts["zyme"] = pts["price"].map(lambda v: f"{v:,.0f}".replace(",", " ") + f" {sym}")

    lvl_names = {"great": "🔥 Puikios", "good": "👍 Geros", "normal": "💙 Įprastos"}
    ss.setdefault("map_lbl", list(lvl_names))
    ss.setdefault("map_n", 40)
    c1, c2 = st.columns([3, 2], vertical_alignment="center")
    show = c1.pills("Kainų žymės", list(lvl_names), selection_mode="multi", key="map_lbl",
                    format_func=lvl_names.get, label_visibility="collapsed") or []
    n_max = c2.select_slider("Kiek kainų rodyti", options=[10, 20, 40, 80, 150, 500], key="map_n",
                             format_func=lambda v: "visas" if v == 500 else str(v))
    vis = pts[pts["lvl"].isin(show)].sort_values("price")
    with_label = set(vis.head(n_max)["destination"])

    org = [(places[o][0], places[o][3], places[o][4]) for o in best["origin"].unique()
           if o in places and places[o][3] is not None]
    lat0 = org[0][1] if org else float(pts["lat"].median())
    lon0 = org[0][2] if org else float(pts["lon"].median())

    m = folium.Map(location=[lat0, lon0], zoom_start=4, tiles="Esri.WorldGrayCanvas", control_scale=True,
                   world_copy_jump=True, min_zoom=2)
    m.get_root().header.add_child(folium.Element("""<style>
      .pp{position:absolute;transform:translate(-50%,-50%);white-space:nowrap;font:800 12px/1 'Source Sans Pro',Arial,sans-serif;
          padding:5px 8px;border-radius:999px;background:#fff;color:#0058e6;border:2px solid #1478ff;
          box-shadow:0 3px 10px rgba(8,44,84,.25);cursor:pointer}
      .pp.great{background:#ff6a1a;border-color:#fff;color:#fff}
      .pp.good{background:#16a34a;border-color:#fff;color:#fff}
      .pp:hover{transform:translate(-50%,-50%) scale(1.12);z-index:999}
      .po{position:absolute;transform:translate(-50%,-50%);white-space:nowrap;font:900 12px/1 'Source Sans Pro',Arial,sans-serif;
          padding:6px 9px;border-radius:999px;background:#061b34;color:#fff;box-shadow:0 3px 10px rgba(0,0,0,.3)}
      .leaflet-tooltip{font:700 13px 'Source Sans Pro',Arial,sans-serif;border-radius:10px}
    </style>"""))
    for _, r in vis.iterrows():
        tip = f"{r['miestas']} ({r['destination']}) · {r['zyme']}"
        if r["destination"] in with_label:
            folium.Marker([r["lat"], r["lon"]], tooltip=tip,
                          icon=folium.DivIcon(html=f'<div class="pp {r["lvl"]}">{esc(r["zyme"])}</div>',
                                              icon_size=(0, 0), icon_anchor=(0, 0))).add_to(m)
        else:
            folium.CircleMarker([r["lat"], r["lon"]], radius=6, color="#ffffff", weight=2, fill=True,
                                fill_color=LEVEL_COLOR[deal_level(r["nuolaida"])], fill_opacity=1,
                                tooltip=tip).add_to(m)
    for name, la, lo in org:
        folium.Marker([la, lo], tooltip=f"Išvykimas: {name}",
                      icon=folium.DivIcon(html=f'<div class="po">★ {esc(name)}</div>',
                                          icon_size=(0, 0), icon_anchor=(0, 0))).add_to(m)

    # Pradinis vaizdas: šalies miestai arba išvykimo vieta + artimiausios 80 % krypčių
    base = vis if not vis.empty else pts
    if focus_points:
        lats, lons = list(base["lat"]), list(base["lon"])
    else:
        dist = ((base["lat"] - lat0) ** 2 + (base["lon"] - lon0) ** 2) ** 0.5
        near = base[dist <= dist.quantile(0.8)] if len(base) > 4 else base
        lats, lons = list(near["lat"]) + [lat0], list(near["lon"]) + [lon0]
    m.fit_bounds([[min(lats), min(lons)], [max(lats), max(lons)]], padding=(30, 30))
    folium_plugins.Fullscreen(position="topright", title="Visas ekranas", title_cancel="Uždaryti").add_to(m)

    st.markdown(
        '<div class="map-legend"><span><i style="background:#ff6a1a"></i>🔥 Puiki kaina (≥ 20 % pigiau)</span>'
        '<span><i style="background:#16a34a"></i>👍 Gera (≥ 10 %)</span>'
        '<span><i style="background:#1478ff"></i>Įprasta</span><span>★ Išvykimas</span>'
        '<span style="color:#5b6b82">Priartinkite pirštais / pelės ratuku, paspauskite kainą</span></div>',
        unsafe_allow_html=True)
    out = st_folium(m, height=500, use_container_width=True, key="fmap",
                    returned_objects=["last_object_clicked_tooltip"])
    tip = (out or {}).get("last_object_clicked_tooltip") or ""
    found = re.search(r"\(([A-Z]{3})\)", tip)
    return found.group(1) if found else None

# ---------- Papildomi nemokami API ----------
WMO_RAIN_MM = 1.0   # diena laikoma lietinga, kai iškrito ≥ 1 mm


@st.cache_data(ttl=7 * 24 * 3600, show_spinner=False)
def fetch_climate(lat: float, lon: float, start: dt.date, end: dt.date) -> pd.DataFrame:
    """Open-Meteo (nemokamas, be rakto): praėjusių metų tų pačių dienų orai – kaip „tipiški“ orai kelionės metu."""
    s0, e0 = start - dt.timedelta(days=365), end - dt.timedelta(days=365)
    latest = dt.date.today() - dt.timedelta(days=7)
    if e0 > latest:                       # archyve duomenys būna ~5 d. vėluojantys
        s0, e0 = s0 - dt.timedelta(days=365), e0 - dt.timedelta(days=365)
    try:
        r = requests.get("https://archive-api.open-meteo.com/v1/archive", timeout=25, params={
            "latitude": lat, "longitude": lon, "start_date": s0.isoformat(), "end_date": e0.isoformat(),
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,sunshine_duration",
            "timezone": "auto"})
        r.raise_for_status()
        d = pd.DataFrame(r.json()["daily"])
    except (requests.RequestException, ValueError, KeyError):
        return pd.DataFrame()
    d["time"] = pd.to_datetime(d["time"])
    d["menuo"] = (d["time"] + pd.DateOffset(years=(start.year - s0.year))).dt.strftime("%Y-%m")
    g = d.groupby("menuo").agg(tmax=("temperature_2m_max", "mean"), tmin=("temperature_2m_min", "mean"),
                               lietus=("precipitation_sum", lambda x: int((x >= WMO_RAIN_MM).sum())),
                               dienos=("precipitation_sum", "size"),
                               saule=("sunshine_duration", lambda x: x.mean() / 3600))
    return g.reset_index()


def _wx_icon(tmax, rain_share):
    return "☀️" if tmax >= 24 and rain_share < 0.3 else "🌧️" if rain_share >= 0.45 else "⛅" if tmax >= 10 else "❄️"


@st.cache_data(ttl=7 * 24 * 3600, show_spinner=False)
def fetch_climate_many(coords: tuple, start: dt.date, end: dt.date) -> dict:
    """Open-Meteo: praėjusių metų orai kelioms vietoms viena užklausa. Grąžina {(lat, lon): mėnesių lentelė}."""
    out = {}
    s0, e0 = start - dt.timedelta(days=365), end - dt.timedelta(days=365)
    if e0 > dt.date.today() - dt.timedelta(days=7):
        s0, e0 = s0 - dt.timedelta(days=365), e0 - dt.timedelta(days=365)
    shift = start.year - s0.year
    for i in range(0, len(coords), 40):
        chunk = coords[i:i + 40]
        try:
            r = requests.get("https://archive-api.open-meteo.com/v1/archive", timeout=40, params={
                "latitude": ",".join(f"{c[0]:.3f}" for c in chunk), "longitude": ",".join(f"{c[1]:.3f}" for c in chunk),
                "start_date": s0.isoformat(), "end_date": e0.isoformat(),
                "daily": "temperature_2m_max,precipitation_sum", "timezone": "auto"})
            r.raise_for_status()
            js = r.json()
        except (requests.RequestException, ValueError):
            continue
        for c, item in zip(chunk, js if isinstance(js, list) else [js]):
            try:
                d = pd.DataFrame(item["daily"])
                d["menuo"] = (pd.to_datetime(d["time"]) + pd.DateOffset(years=shift)).dt.strftime("%Y-%m")
                out[c] = d.groupby("menuo").agg(tmax=("temperature_2m_max", "mean"),
                                                lietus=("precipitation_sum", lambda x: int((x >= WMO_RAIN_MM).sum())),
                                                dienos=("precipitation_sum", "size"))
            except (KeyError, ValueError, TypeError):
                continue
    return out


def weather_for(rows: pd.DataFrame, start, end) -> dict:
    """{(kryptis, mėnuo): (ikona, temperatūra, lietingų dienų)} pasiūlymų kortelėms."""
    pts = rows.dropna(subset=["lat", "lon"])
    if pts.empty:
        return {}
    coords = tuple(sorted({(round(float(a), 2), round(float(b), 2)) for a, b in zip(pts["lat"], pts["lon"])}))
    clim = fetch_climate_many(coords, start, end)
    out = {}
    for _, r in pts.iterrows():
        t = clim.get((round(float(r["lat"]), 2), round(float(r["lon"]), 2)))
        if t is not None and r["menuo"] in t.index:
            m = t.loc[r["menuo"]]
            share = m["lietus"] / max(m["dienos"], 1)
            per30 = int(round(share * 30))
            out[(r["destination"], r["menuo"])] = (_wx_icon(m["tmax"], share), m["tmax"], per30)
    return out


def climate_cards(clim: pd.DataFrame):
    if clim.empty:
        box("Orų duomenų gauti nepavyko.", "warn")
        return
    cards = []
    for _, r in clim.iterrows():
        icon = "☀️" if r["tmax"] >= 24 and r["lietus"] / r["dienos"] < 0.3 else \
               "🌧️" if r["lietus"] / r["dienos"] >= 0.45 else "⛅" if r["tmax"] >= 10 else "❄️"
        cards.append(
            f'<div class="kpi-card"><div class="kpi-label">{esc(month_label(r["menuo"]))}</div>'
            f'<div class="kpi-value">{icon} {r["tmax"]:.0f}° <span style="font-size:16px;color:#5b6b82">/ {r["tmin"]:.0f}°</span></div>'
            f'<div class="kpi-sub">🌧 {int(r["lietus"])} lietingos d. iš {int(r["dienos"])} · ☀ {r["saule"]:.0f} val./d.</div></div>'
        )
    st.markdown(f'<div class="kpi-row">{"".join(cards)}</div>', unsafe_allow_html=True)
    st.caption("Orų duomenys: Open-Meteo.com (CC BY 4.0), praėjusių metų tas pats laikotarpis.")


@st.cache_data(ttl=900, show_spinner=False)
def ignav_live(key: str, origin: str, destination: str, dep: str, ret: str | None, market: str) -> dict:
    """Ignav (1 000 nemokamų užklausų): tikra, šiuo metu galiojanti kaina konkrečioms datoms."""
    body = {"origin": origin, "destination": destination, "departure_date": dep, "adults": 1, "market": market}
    path = "one-way"
    if ret:
        body["return_date"], path = ret, "round-trip"
    try:
        r = requests.post(f"https://ignav.com/api/fares/{path}", json=body, timeout=40,
                          headers={"X-Api-Key": key, "Content-Type": "application/json"})
    except requests.RequestException as e:
        return {"error": str(e)}
    if not r.ok:
        return {"error": f"{r.status_code}: {r.text[:160]}"}
    its = (r.json() or {}).get("itineraries") or []
    best_it = None
    for it in its:
        p = (it.get("price") or {}).get("amount")
        if p is not None and (best_it is None or p < best_it["price"]["amount"]):
            best_it = it
    if not best_it:
        return {"error": "Šioms datoms skrydžių nerasta."}
    out = best_it.get("outbound") or {}
    carrier = out.get("carrier")
    if isinstance(carrier, dict):
        carrier = carrier.get("name") or carrier.get("code")
    return {"price": best_it["price"]["amount"], "currency": best_it["price"].get("currency", ""),
            "carrier": carrier or "", "stops": max(len(out.get("segments") or [1]) - 1, 0),
            "minutes": out.get("duration_minutes"), "count": len(its)}


def live_check(key, rows, market):
    cards = []
    for _, r in rows.iterrows():
        res = ignav_live(key, r["origin"], r["destination"], r["isv"].strftime("%Y-%m-%d"),
                         r["gr"].strftime("%Y-%m-%d") if pd.notna(r["gr"]) else None, market)
        when = short_date(r["isv"]) + (f" → {short_date(r['gr'])}" if pd.notna(r["gr"]) else "")
        if "error" in res:
            body = f'<div class="kpi-sub" style="color:#b42318">⚠️ {esc(res["error"])}</div>'
            value = "–"
        else:
            diff = res["price"] - r["price"] if res["currency"].upper() == cur.upper() else None
            trend = ("" if diff is None else
                     f' · <b style="color:{"#16a34a" if diff <= 0 else "#b42318"}">'
                     f'{"−" if diff <= 0 else "+"}{abs(diff):.0f} nuo talpyklos</b>')
            value = f'{res["price"]:,.0f}'.replace(",", " ") + f' {esc(res["currency"])}'
            body = (f'<div class="kpi-sub">{esc(res["carrier"])} · '
                    f'{"tiesioginis" if res["stops"] == 0 else str(res["stops"]) + " persėd."}'
                    f'{" · " + hours(res["minutes"]) if res["minutes"] else ""}{trend}</div>')
        cards.append(f'<div class="kpi-card"><div class="kpi-label">{esc(when)}</div>'
                     f'<div class="kpi-value">{value}</div>{body}</div>')
    st.markdown(f'<div class="kpi-row">{"".join(cards)}</div>', unsafe_allow_html=True)
    st.caption("Tikros kainos: Ignav API, 1 asmuo, ekonominė klasė. Prieš pirkdami kainą dar patikrinkite pardavėjo svetainėje.")


# ---------- Google Flights (per SerpApi „Google Travel Explore“, 250 nemokamų paieškų / mėn.) ----------
SERPAPI = "https://serpapi.com/search.json"


@st.cache_data(ttl=7 * 24 * 3600, show_spinner=False)
def load_airports() -> tuple[dict, dict]:
    """Oro uostas -> miesto kodas; miestas -> pagrindinis oro uostas (Google naudoja oro uostų kodus)."""
    a2c, c2a = {}, {}
    try:
        for p in requests.get(f"{API}/data/en/airports.json", timeout=25).json():
            code, city = p.get("code"), p.get("city_code")
            if not code or not city:
                continue
            a2c[code] = city
            if p.get("flightable", True) and p.get("iata_type", "airport") == "airport":
                c2a.setdefault(city, code)
    except (requests.RequestException, ValueError):
        pass
    return a2c, c2a


@st.cache_data(ttl=600, show_spinner=False)
def serp_left(key) -> int | None:
    """Kiek nemokamų Google paieškų liko šį mėnesį (ši užklausa pati kvotos nenaudoja)."""
    try:
        js = requests.get("https://serpapi.com/account.json", params={"api_key": key}, timeout=15).json()
        v = js.get("total_searches_left", js.get("plan_searches_left"))
        return int(v) if v is not None else None
    except (requests.RequestException, ValueError, TypeError):
        return None


def _travel_duration(days) -> str:
    lo, hi = days
    mid = (lo + hi) / 2
    return "1" if mid <= 4 else "2" if mid <= 10 else "3"


def _month_param(start: dt.date, end: dt.date) -> str:
    return str(start.month) if (start.year, start.month) == (end.year, end.month) else "0"


@st.cache_data(ttl=12 * 3600, show_spinner=False)
def google_explore(key, origin, arrival, one_way, direct, currency, month, duration) -> list[dict]:
    """Google Travel Explore: kryptys (arba konkrečios krypties pigiausios datos) su kainomis."""
    params = {"engine": "google_travel_explore", "api_key": key, "departure_id": origin, "currency": currency.upper(),
              "hl": "en", "gl": "lt", "type": "2" if one_way else "1", "month": month, "travel_duration": duration}
    if arrival:
        params["arrival_id"] = arrival
    if direct:
        params["stops"] = "1"
    try:
        r = requests.get(SERPAPI, params=params, timeout=60)
        js = r.json()
    except (requests.RequestException, ValueError) as e:
        raise ApiError(f"Google (SerpApi): {e}") from e
    if not r.ok or js.get("error"):
        raise ApiError(f"Google (SerpApi): {js.get('error') or r.status_code}")
    a2c, _ = load_airports()
    out = []
    for d in js.get("destinations") or []:
        ap = (d.get("destination_airport") or {}).get("code")
        price = d.get("flight_price")
        if not ap or price is None or not d.get("start_date"):
            continue
        out.append({"origin": origin, "destination": a2c.get(ap, ap), "price": price,
                    "departure_at": d.get("start_date"), "return_at": None if one_way else d.get("end_date"),
                    "transfers": d.get("number_of_stops"), "airline": d.get("airline_code") or d.get("airline"),
                    "duration": d.get("flight_duration"), "link": d.get("link"), "saltinis": "Google"})
    if arrival and js.get("start_date"):          # konkreti kryptis – pigiausios datos ir skrydžiai
        fl = sorted((f for f in js.get("flights") or [] if f.get("price") is not None), key=lambda f: f["price"])
        if fl:
            f = fl[0]
            out.append({"origin": origin, "destination": a2c.get(arrival, arrival), "price": f["price"],
                        "departure_at": js.get("start_date"), "return_at": None if one_way else js.get("end_date"),
                        "transfers": f.get("number_of_stops"), "airline": f.get("airline_code") or f.get("airline"),
                        "duration": f.get("duration"), "link": js.get("google_flights_link"), "saltinis": "Google"})
    return out


# ---------- Omio: autobusai ir traukiniai (Travelpayouts duomenų failas, nemokamai) ----------
OMIO_FEED = "https://suggest.travelpayouts.com/uaca/v1/get_data_forward?service=omio_feed_routes"


def _num(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    m = re.search(r"\d+(?:[.,]\d+)?", str(v))
    return float(m.group(0).replace(",", ".")) if m else None


@st.cache_data(ttl=24 * 3600, show_spinner=False)
def load_omio() -> pd.DataFrame:
    """Omio populiarių maršrutų failas: iš kur, į kur, mažiausia autobuso ir traukinio kaina."""
    try:
        r = requests.get(OMIO_FEED, timeout=60)
        r.raise_for_status()
        raw = r.content
    except requests.RequestException:
        return pd.DataFrame()
    if raw[:2] == b"PK":                                   # zip archyvas
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            raw = z.read(z.namelist()[0])
    text = raw.decode("utf-8-sig", errors="replace").strip()
    df = None
    try:
        if text[:1] in "[{":
            js = pd.read_json(io.StringIO(text))
            df = pd.json_normalize(js.to_dict("records")) if isinstance(js, pd.DataFrame) else None
        elif text[:1] == "<":
            df = pd.read_xml(io.StringIO(text))
        else:
            first = text.splitlines()[0]
            sep = max([",", ";", "\t", "|"], key=first.count)
            df = pd.read_csv(io.StringIO(text), sep=sep)
    except Exception:
        return pd.DataFrame()
    if df is None or df.empty:
        return pd.DataFrame()
    cols = {c.lower().strip(): c for c in df.columns}
    pick = lambda name: df[cols[name]] if name in cols else None
    out = pd.DataFrame({
        "is": pick("shippinglabel"), "i": pick("text3"), "pavadinimas": pick("name"),
        "populiarumas": pick("numeric1"), "lat": pick("numeric2"), "lon": pick("numeric3"),
        "autobusas": pick("money2"), "traukinys": pick("money3"), "valiuta": pick("currency"),
        "nuoroda": pick("url"), "nuotrauka": pick("imageurl"),
    })
    for c in ("autobusas", "traukinys", "lat", "lon", "populiarumas"):
        out[c] = out[c].map(_num)
    out["is_l"] = out["is"].astype(str).str.lower().str.strip()
    out["i_l"] = out["i"].astype(str).str.lower().str.strip()
    out["nuo"] = out[["autobusas", "traukinys"]].min(axis=1)
    return out.dropna(subset=["nuo"])


def omio_routes(omio: pd.DataFrame, city: str) -> pd.DataFrame:
    if omio.empty or not city:
        return pd.DataFrame()
    return omio[omio["is_l"] == city.lower()].sort_values("nuo")


def omio_price(omio: pd.DataFrame, frm: str, to: str):
    """Pigiausias autobusas/traukinys tarp dviejų miestų (arba None)."""
    if omio.empty or not frm or not to:
        return None
    m = omio[(omio["is_l"] == frm.lower()) & (omio["i_l"] == to.lower())]
    return None if m.empty else m.sort_values("nuo").iloc[0]


def ground_cards(rows: pd.DataFrame, limit=12):
    cards = []
    for _, r in rows.head(limit).iterrows():
        cur_ = esc(r["valiuta"] or "")
        modes = []
        if pd.notna(r["traukinys"]):
            modes.append(f'<span class="tag">🚆 traukinys nuo {r["traukinys"]:.0f} {cur_}</span>')
        if pd.notna(r["autobusas"]):
            modes.append(f'<span class="tag">🚌 autobusas nuo {r["autobusas"]:.0f} {cur_}</span>')
        cards.append(
            f'<a class="deal-card" href="{esc(r["nuoroda"])}" target="_blank" rel="noopener">'
            f'<div class="deal-top"><div class="deal-flag">{"🚆" if pd.notna(r["traukinys"]) else "🚌"}</div><div>'
            f'<div class="deal-city">{esc(r["i"])}</div><div class="deal-country">iš {esc(r["is"])} · Omio</div></div></div>'
            f'<div class="deal-price" style="margin-top:12px">{r["nuo"]:.0f} <span>{cur_}</span></div>'
            f'<div class="deal-tags">{"".join(modes)}</div>'
            f'<div class="deal-cta"><div>Žiūrėti Omio ↗</div></div></a>'
        )
    st.markdown(f'<div class="deal-grid">{"".join(cards)}</div>', unsafe_allow_html=True)


# ============================================================
# Būsena
# ============================================================
places, cities, country_opts = load_places()
city_label = {v: k for k, v in cities.items()}

for k, v in {**FILTER_DEFAULTS, "view": VIEW_ANY, "dest_sb": ANYWHERE, "preset": "3 mėn.",
             "period": preset_range("3 mėn."), "trip": "↔ Į abi puses", "sort": "cheap",
             "origins": ["Vilnius (VNO)"], "days": (3, 10), "regions": []}.items():
    st.session_state.setdefault(k, v)
ss = st.session_state

# ============================================================
# Soninis meniu – navigacija ir nustatymai
# ============================================================
def _secret(name):
    try:
        return st.secrets.get(name, "")
    except Exception:
        return ""


token = _secret("TRAVELPAYOUTS_TOKEN")
ignav_key = _secret("IGNAV_API_KEY") if ENABLE_IGNAV else ""
serp_key = _secret("SERPAPI_KEY")
ignav_market = "LT"

with st.container(key="topbar"):
    b1, b2, b3 = st.columns([6, 1.1, 1.25], vertical_alignment="center")
    b1.markdown('<div class="brand"><div class="brand-icon">✈️</div><div>Pigūs skrydžiai</div></div>',
                unsafe_allow_html=True)
    with b2.popover("ℹ️ Pagalba", width="stretch"):
        st.markdown(
            "1. Pasirinkite **iš kur** ir **kada**.\n"
            "2. **Į kur**: *🌍 Bet kur*, **šalis** (pvz. *Ispanija · visa šalis*) arba **miestas**. "
            "Populiariausios kryptys – sąrašo viršuje.\n"
            "3. Rezultatai atsinaujina **patys**.\n"
            "4. Siaurinkite filtrais virš rezultatų, žemėlapyje spauskite kainą.\n\n"
            "🔥 **Puiki kaina** – bent 20 % pigiau nei įprastai šia kryptimi, 👍 **gera** – bent 10 %.\n\n"
            "Kainos iš Aviasales paieškų talpyklos (2–7 d.), todėl prieš pirkdami jas patikrinkite."
        )
    with b3.popover("⚙️ Nustatymai", width="stretch"):
        currency = st.selectbox("Valiuta", ["eur", "usd", "pln"], format_func=str.upper)
        market = st.text_input("Rinka (market)", value="", help="Pvz. lt, pl, de. Tuščia – numatytoji.") or None
        if not token:
            token = st.text_input("Travelpayouts API raktas", type="password",
                                  help="Geriau įrašykite į Streamlit Secrets kaip TRAVELPAYOUTS_TOKEN")
        if not serp_key:
            serp_key = st.text_input("Google Flights (SerpApi) raktas", type="password",
                                     help="Nemokamai 250 paieškų / mėn.: serpapi.com. Secrets: SERPAPI_KEY")
        left = serp_left(serp_key) if serp_key else None
        if left is not None:
            st.caption(f"Google Flights: liko **{left}** nemokamų paieškų šį mėnesį.")
        use_google = st.toggle("Ieškoti ir Google Flights", value=bool(serp_key) and (left is None or left > 0),
                               disabled=not serp_key or left == 0,
                               help="Papildomai ieško Google Flights. Viena paieška ≈ 1 iš 250 nemokamų per mėnesį; "
                                    "rezultatai saugomi 12 val., todėl kartojant paiešką kvota nenaudojama.")

sel_dest = ss.get("dest_sb")
if sel_dest in (None, ANYWHERE):
    view = VIEW_ANY
elif sel_dest in country_opts:
    view = VIEW_COUNTRY
else:
    view = VIEW_DEST
country_cc = country_opts.get(sel_dest) if view == VIEW_COUNTRY else None
country_name = LT_COUNTRY.get(country_cc, sel_dest.split(" · visa šalis")[0]) if country_cc else ""
cur = currency

# ============================================================
# Hero + paieškos kortelė (Google Flights / Skyscanner)
# ============================================================
if view == VIEW_ANY:
    icon, title, text = ("🌍", "Kur skristi pigiausiai?",
                         "Rasime pigiausias kryptis visame pasaulyje arba pasirinktuose regionuose.")
elif view == VIEW_COUNTRY:
    icon, title, text = (flag(country_cc), f"{country_name}: kuris miestas pigiausias?",
                         "Palyginsime visus šios šalies miestus ir parodysime, kur skristi pigiausia.")
else:
    icon, title, text = ("🎯", "Kada pigiausia skristi?",
                         "Kiekvienos dienos kaina kalendoriuje, kainų lygis ir geriausios datos.")
st.markdown(
    f'<div class="hero-card"><div class="hero-inner"><div class="hero-icon">{icon}</div><div>'
    f'<h1 class="hero-title">{esc(title)}</h1><div class="hero-text">{esc(text)}</div></div></div></div>',
    unsafe_allow_html=True,
)

# Populiariausios kryptys – „Į kur“ sąrašo viršuje (kaip Skyscanner / Ryanair)
_pop = popular_codes(token, [ORIGINS[o] for o in ss.get("origins", []) if o in ORIGINS], currency) if token else []
_pop_cities = [city_label[c] for c in _pop if c in city_label]
_cc_label = {cc: lbl for lbl, cc in country_opts.items()}
_pop_countries = list(dict.fromkeys(_cc_label[places[c][2]] for c in _pop
                                    if c in places and places[c][2] in _cc_label))
dest_options = list(dict.fromkeys([ANYWHERE] + _pop_countries + _pop_cities + list(country_opts) + list(cities)))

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
    dest_label = c_to.selectbox("Į kur", dest_options, key="dest_sb", on_change=_dest_changed,
                                placeholder="Bet kur, šalis arba miestas…",
                                help="Populiariausios kryptys iš jūsų miesto rodomos sąrašo viršuje.")
    destination = cities.get(dest_label) if view == VIEW_DEST else None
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
    else:
        bcols = st.columns([1, 1, 3])
        bcols[0].container(key="everywhere").button("🌍 Grįžti į „Bet kur“", on_click=_go_anywhere, width="stretch")
        if view == VIEW_DEST and ss.get("back_country") in country_opts:
            bcols[1].container(key="everywhere_back").button(
                f"↩ Atgal į {ss['back_country'].split(' · visa šalis')[0].split(' (')[0]}", on_click=_back_to_country,
                width="stretch")

if not token:
    box('🔑 Reikalingas Travelpayouts API raktas. Įrašykite jį į Streamlit Secrets kaip <b>TRAVELPAYOUTS_TOKEN</b> '
        'arba laikinai įklijuokite viršuje → ⚙️ Nustatymai. Raktą gausite nemokamai: '
        'travelpayouts.com → Aviasales programa → Profile → API token.')
    st.stop()
if not origins:
    box("Pasirinkite bent vieną išvykimo oro uostą.")
    st.stop()
if view == VIEW_DEST and not destination:
    box("„Į kur“ laukelyje įrašykite šalį ar miestą, pvz. <b>Spain</b> arba <b>Barcelona</b>.")
    st.stop()

# ============================================================
# Automatinė paieška (kaip Google Flights – be „Ieškoti“ mygtuko)
# Šalies paieška naudoja tuos pačius „Bet kur“ duomenis, tik atrenka vieną šalį.
# ============================================================
state_key = "res_dest" if view == VIEW_DEST else "res_any"
months = months_between(start, end)
direct = ss["f_stops"] == "direct"
gkey = serp_key if (serp_key and use_google) else None
gmonth, gdur = _month_param(start, end), _travel_duration(days if not one_way else (7, 7))
params = (tuple(origins), destination, tuple(months), one_way, direct, currency, market, bool(gkey), gmonth, gdur)
res = ss.get(state_key)
if res is None or res["params"] != params:
    df_raw, errors = collect(token, origins, destination, months, one_way, direct, currency,
                             view != VIEW_DEST, market, places, gkey=gkey, gmonth=gmonth, gdur=gdur)
    res = ss[state_key] = {"params": params, "df": df_raw, "errors": errors}

for e in res["errors"]:
    box(f"⚠️ {esc(e)}", "warn")
raw = res["df"]
if view == VIEW_COUNTRY and raw is not None and not raw.empty:
    raw = raw[raw["cc"] == country_cc]
home = origins[0]
home_city = places.get(home, (home,))[0]
omio = load_omio() if ENABLE_OMIO else pd.DataFrame()

if view == VIEW_COUNTRY and (raw is None or raw.empty):
    box(f"Šiuo laikotarpiu skrydžių į {esc(country_name)} kainų neradome. Pabandykite ilgesnį laikotarpį "
        "(pvz. <b>6 mėn.</b>) arba kitą išvykimo oro uostą.", "warn")
    st.stop()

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
    "airlines": f"🛩️ Aviakomp. ({len(ss['f_airlines'])})" if active["airlines"] else "🛩️ Aviakompanijos",
    "days": f"📆 {', '.join(ss['f_weekdays'])}" if active["days"] else "📆 Dienos",
    "hours": f"⏱ iki {ss['f_hours']} val." if active["hours"] else "⏱ Trukmė",
}

with st.container(key="filterbar"):
    cols = st.columns([1.1, 1.05, 1.3, 1.1, 1.05, 1.35, 0.85], vertical_alignment="center")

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
if view != VIEW_DEST:
    ordered = {k: v.drop_duplicates("destination") for k, v in ordered.items()}
tab_info = {
    "cheap": money(ordered["cheap"].iloc[0]["price"], cur),
    "pop": ordered["pop"].iloc[0]["miestas"] if view != VIEW_DEST else money(ordered["pop"].iloc[0]["price"], cur),
    "best": money(ordered["best"].iloc[0]["price"], cur),
    "fast": hours(ordered["fast"].iloc[0]["trukme"]) or money(ordered["fast"].iloc[0]["price"], cur),
}
st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
sort = st.segmented_control("Rikiuoti", list(SORTS), key="sort", label_visibility="collapsed",
                            format_func=lambda k: f"{SORTS[k]} · {tab_info[k]}") or "cheap"
best = ordered[sort]
uniq = df.drop_duplicates(["origin", "destination", "isv", "gr"])
great = int((uniq["nuolaida"] >= GREAT_DEAL).sum())


def map_with_pick(best_, **kw):
    picked = price_map(best_, cur, **kw)
    if picked is None:
        return
    sel = best_[best_["destination"] == picked]
    if sel.empty:
        return
    c1, c2 = st.columns([1, 2.2])
    with c1:
        deal_cards(sel.head(1), cur, one_way, home=home, omio=omio, wx=weather_for(sel.head(1), start, end))
    with c2:
        r0 = sel.iloc[0]
        if pd.notna(r0["lat"]):
            d0 = r0["isv"].date()
            clim = fetch_climate(float(r0["lat"]), float(r0["lon"]), d0, d0 + dt.timedelta(days=6))
            st.markdown(f'<div class="section-title" style="margin-top:6px">🌤️ Orai {esc(r0["miestas"])} tuo metu</div>',
                        unsafe_allow_html=True)
            climate_cards(clim)


if view == VIEW_ANY:
    cheapest = df.loc[df["price"].idxmin()]
    m_min = df.groupby("menuo")["price"].min()
    top_deal = df.loc[df["nuolaida"].idxmax()]
    kpis([
        ("Pigiausia kryptis", f"{flag(cheapest['cc'])} {cheapest['miestas']}", money(cheapest["price"], cur)),
        ("Rasta krypčių", str(best["destination"].nunique()), f"{best['salis'].nunique()} šalys"),
        ("Pigiausias mėnuo", month_label(m_min.idxmin()), f"nuo {money(m_min.min(), cur)}"),
        ("Didžiausia nuolaida", f"−{top_deal['nuolaida']:.0%}" if top_deal["nuolaida"] > 0 else "–",
         f"{top_deal['miestas']} · {great} puikios"),
    ])
    section("🗺️ Kainų žemėlapis", "Paspauskite tašką – atsiras pasiūlymo kortelė ir orai")
    ground = omio_routes(omio, home_city) if ENABLE_OMIO else pd.DataFrame()
    map_with_pick(best, ground=ground)
    if len(regions) != 1:
        section("Regionai", "Pigiausia kaina kiekviename regione")
        region_cards(df.sort_values("price").drop_duplicates("destination"), cur)
    section(f"Geriausi pasiūlymai · {SORTS[sort]}", "Paspauskite kortelę – atsidarys Aviasales su tikslia kaina")
    deal_cards(best.head(12), cur, one_way, home=home, omio=omio, wx=weather_for(best.head(12), start, end))
    if ENABLE_OMIO and not ground.empty:
        section(f"🚆🚌 Traukiniu ar autobusu iš {home_city}",
                "Pigiausios Omio kainos populiariais maršrutais – kartais pigiau nei skristi")
        ground_cards(ground)
    section("Pigiausia kaina pagal mėnesį")
    month_chart(df, cur)
    section("Visos kryptys")
    countries = sorted(c for c in best["salis"].unique() if c)
    pick = st.multiselect("Filtruoti pagal šalį", countries, placeholder="Visos šalys")
    show_table(best[best["salis"].isin(pick)] if pick else best, cur, one_way)

elif view == VIEW_COUNTRY:
    cheapest = best.sort_values("price").iloc[0]
    m_min = df.groupby("menuo")["price"].min()
    kpis([
        ("Pigiausias miestas", cheapest["miestas"], money(cheapest["price"], cur)),
        ("Rasta miestų", str(best["destination"].nunique()), f"{country_name}"),
        ("Pigiausias mėnuo", month_label(m_min.idxmin()), f"nuo {money(m_min.min(), cur)}"),
        ("Puikios kainos", str(great), f"≥ {GREAT_DEAL:.0%} pigiau nei įprastai"),
    ])
    section("🏆 Miestų palyginimas", "Pigiausia rasta kaina į kiekvieną miestą (spalva – nuolaida nuo įprastos)")
    city_chart(best, cur)
    section("🗺️ Žemėlapis", "Paspauskite tašką – atsiras pasiūlymo kortelė ir orai")
    map_with_pick(best, focus_points=True)
    section(f"Miestai · {SORTS[sort]}", "Paspauskite kortelę – atsidarys Aviasales su tikslia kaina")
    deal_cards(best.head(12), cur, one_way, home=home, omio=omio, wx=weather_for(best.head(12), start, end))
    section("📅 Kainų kalendorius pasirinktam miestui", "Pasirinkite miestą – atsidarys jo kalendorius ir geriausios datos")
    city_opts = [c for c in best["destination"].tolist() if c in city_label][:12]
    if city_opts:
        st.pills("Miestas", city_opts, key="city_pick", on_change=_open_city, label_visibility="collapsed",
                 format_func=lambda c: f"{places.get(c, (c,))[0]} · {money(best.loc[best['destination'] == c, 'price'].min(), cur)}")
    section("Pigiausia kaina pagal mėnesį")
    month_chart(df, cur)
    section("Visi miestai")
    show_table(best, cur, one_way)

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
    if ENABLE_IGNAV and ignav_key:
        section("✅ Tikra kaina dabar", "Patikrinkite, ar pigiausios datos vis dar tokios pigios (Ignav)")
        live_rows = df.sort_values("price").drop_duplicates(["isv", "gr"]).head(3)
        if st.button("🔄 Patikrinti 3 pigiausias datas", key="live_btn"):
            ss["live_for"] = (destination, tuple(live_rows["isv"].astype(str)))
        if ss.get("live_for") == (destination, tuple(live_rows["isv"].astype(str))):
            with st.spinner("Tikrinu tikras kainas…"):
                live_check(ignav_key, live_rows, ignav_market)
    section("📅 Kainų kalendorius",
            "Pigiausia kaina kiekvieną išvykimo dieną: žalia – pigu, raudona – brangu, pilka – kainų nėra")
    price_calendar(df, cur, start, end)
    dlat, dlon = (places.get(destination) or (None,) * 5)[3:5]
    if dlat is not None:
        section("🌤️ Orai kelionės metu", "Vidutinė dienos / nakties temperatūra, lietingos dienos ir saulė")
        climate_cards(fetch_climate(float(dlat), float(dlon), start, end))
    section(f"Geriausios datos · {SORTS[sort]}")
    _bd = best.drop_duplicates(["isv", "gr"]).head(8)
    deal_cards(_bd, cur, one_way, by_date=True, home=home, omio=omio, wx=weather_for(_bd, start, end))
    section("Pigiausia kaina pagal mėnesį")
    month_chart(df, cur)
    section("Visi variantai")
    show_table(best.drop_duplicates(["origin", "isv", "gr", "price"]).head(100), cur, one_way)
