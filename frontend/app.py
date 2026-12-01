import streamlit as st
import requests
import os
from pathlib import Path
import pandas as pd
import plotly.express as px
from urllib.parse import quote
from datetime import date
import math
import folium
from folium.plugins import MarkerCluster
from streamlit_folium import st_folium
import html
import re
# ==========================================
# 1. CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="InternGo",
    page_icon=str(Path(__file__).resolve().parent.parent / "assests" / "interngo.png"),
    layout="wide"
)

try:
    API_URL = st.secrets.get("API_URL", os.getenv("API_URL", "http://127.0.0.1:8000"))
except Exception:
    API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
API_URL = API_URL.rstrip("/")
PAGE_SIZE = 6


# ==========================================
# AUTHENTIFICATION - SESSION UTILISATEUR
# ==========================================

if "access_token" not in st.session_state:
    st.session_state.access_token = None

if "utilisateur" not in st.session_state:
    st.session_state.utilisateur = None


# ==========================================
# AUTHENTIFICATION - COMMUNICATION API
# ==========================================

def inscrire_utilisateur(nom_complet, email, mot_de_passe):
    response = requests.post(
        f"{API_URL}/api/auth/register",
        json={
            "nom_complet": nom_complet,
            "email": email,
            "mot_de_passe": mot_de_passe
        },
        timeout=10
    )

    return response


def connecter_utilisateur(email, mot_de_passe):
    response = requests.post(
        f"{API_URL}/api/auth/login",
        json={
            "email": email,
            "mot_de_passe": mot_de_passe
        },
        timeout=10
    )

    return response


def enregistrer_session(data):
    st.session_state.access_token = data["access_token"]
    st.session_state.utilisateur = data["utilisateur"]


def deconnecter_utilisateur():
    st.session_state.access_token = None
    st.session_state.utilisateur = None
    st.rerun()


# Initialisation des variables de session
if "active_filters" not in st.session_state:
    st.session_state.active_filters = {
        "q": "",
        "ville": "",
        "secteur": "",
        "type_opportunite": ""
    }

if "page_offset" not in st.session_state:
    st.session_state.page_offset = 0


def get_auth_headers():
    """Retourne les en-têtes contenant le token JWT."""
    token = st.session_state.get("access_token")

    if not token:
        return {}

    return {
        "Authorization": f"Bearer {token}"
    }


# ==========================================
# GESTION DES CANDIDATURES
# ==========================================

def get_candidatures():
    """Récupérer les candidatures de l'utilisateur connecté."""

    response = requests.get(
        f"{API_URL}/api/candidatures",
        headers=get_auth_headers(),
        timeout=10
    )

    response.raise_for_status()
    return response.json()


def ajouter_candidature_api(data):
    """Ajouter une nouvelle candidature."""

    response = requests.post(
        f"{API_URL}/api/candidatures",
        json=data,
        headers=get_auth_headers(),
        timeout=10
    )

    response.raise_for_status()
    return response.json()


def modifier_candidature_api(candidature_id, data):
    """Modifier une candidature existante."""

    response = requests.put(
        f"{API_URL}/api/candidatures/{candidature_id}",
        json=data,
        headers=get_auth_headers(),
        timeout=10
    )

    response.raise_for_status()
    return response.json()


def supprimer_candidature_api(candidature_id):
    """Supprimer une candidature."""

    response = requests.delete(
        f"{API_URL}/api/candidatures/{candidature_id}",
        headers=get_auth_headers(),
        timeout=10
    )

    response.raise_for_status()
    return response.json()

# ==========================================
# GESTION DES FAVORIS
# ==========================================

def get_favoris():
    """Récupérer les favoris de l'utilisateur connecté."""

    response = requests.get(
        f"{API_URL}/api/favoris",
        headers=get_auth_headers(),
        timeout=10
    )

    response.raise_for_status()

    return response.json()


def supprimer_favori_api(favori_id):
    """Supprimer un favori de l'utilisateur connecté."""

    response = requests.delete(
        f"{API_URL}/api/favoris/{favori_id}",
        headers=get_auth_headers(),
        timeout=10
    )

    response.raise_for_status()

    return response.json()


def ajouter_favori_api(type_favori, reference_id):
    """Ajouter une offre ou une entreprise aux favoris."""

    response = requests.post(
        f"{API_URL}/api/favoris",
        params={
            "type_favori": type_favori,
            "reference_id": reference_id
        },
        headers=get_auth_headers(),
        timeout=10
    )

    response.raise_for_status()

    return response.json()

def get_offres_pour_favoris():
    """Récupérer les offres pour afficher les détails des favoris."""

    response = requests.get(
        f"{API_URL}/api/offres",
        params={
            "limit": 200,
            "offset": 0
        },
        timeout=15
    )

    response.raise_for_status()

    data = response.json()

    # Créer un dictionnaire : offer_id -> détails de l'offre
    offres_dict = {
        offre["offer_id"]: offre
        for offre in data.get("offres", [])
    }

    return offres_dict

def get_entreprises_pour_favoris():
    """Récupérer les entreprises pour afficher les détails des favoris."""

    toutes_entreprises = []
    limit = 200
    offset = 0

    while True:
        response = requests.get(
            f"{API_URL}/api/entreprises",
            params={
                "limit": limit,
                "offset": offset
            },
            timeout=20
        )

        response.raise_for_status()

        data = response.json()
        entreprises = data.get("entreprises", [])

        toutes_entreprises.extend(entreprises)

        total = data.get("total", len(toutes_entreprises))

        offset += limit

        if not entreprises or len(toutes_entreprises) >= total:
            break

    # Créer un dictionnaire : company_id -> détails
    entreprises_dict = {
        entreprise["company_id"]: entreprise
        for entreprise in toutes_entreprises
        if entreprise.get("company_id")
    }

    return entreprises_dict

def ajouter_favori_api(type_favori, reference_id):
    """Ajouter une offre ou une entreprise aux favoris."""

    response = requests.post(
        f"{API_URL}/api/favoris",
        params={
            "type_favori": type_favori,
            "reference_id": str(reference_id)
        },
        headers=get_auth_headers(),
        timeout=10
    )

    response.raise_for_status()

    return response.json()


def get_mon_profil():
    try:
        response = requests.get(
            f"{API_URL}/api/auth/me",
            headers=get_auth_headers(),
            timeout=10
        )

        if response.status_code == 200:
            return response.json()

        if response.status_code == 401:
            deconnecter_utilisateur()

        return None

    except requests.exceptions.RequestException:
        return None


# ==========================================
# 2. STYLE CSS - INTERNGo PASTEL
# ==========================================

st.markdown("""
<style>

    /* =====================================
       PALETTE DE COULEURS
    ===================================== */

    :root {
        --blue-dark: #29344B;
        --blue-primary: #7183C4;
        --blue-hover: #5C6EA9;
        --blue-light: #F0F2FB;
        --blue-soft: #E2E7F8;

        --background: #F7F7FA;
        --surface: #FFFFFF;

        --text-primary: #29344B;
        --text-secondary: #627087;

        --border: #E5E7EF;

        --success: #378B76;
        --danger: #C65E6B;

        --shadow: 0 4px 15px rgba(41, 52, 75, 0.055);
        --shadow-hover: 0 8px 22px rgba(113, 131, 196, 0.13);
    }


    /* =====================================
       FOND GENERAL
    ===================================== */

    .stApp {
        background-color: var(--background);
        color: var(--text-primary);
        font-family: 'Segoe UI', Arial, sans-serif;
    }

    [data-testid="stAppViewContainer"] {
        background-color: var(--background);
    }

    [data-testid="stHeader"] {
        background-color: transparent;
    }

    [data-testid="stMain"] {
        background-color: var(--background);
    }

    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
    }


    /* =====================================
       TITRES ET TEXTES
    ===================================== */

    h1 {
        color: var(--blue-dark) !important;
        font-weight: 800 !important;
        letter-spacing: -0.8px;
        padding-bottom: 8px;
    }

    h2 {
        color: var(--blue-dark) !important;
        font-weight: 700 !important;
    }

    h3 {
        color: #53668F !important;
        font-weight: 650 !important;
    }

    p, li {
        color: var(--text-primary);
    }

    label {
        color: var(--text-primary) !important;
        font-weight: 500 !important;
    }

    [data-testid="stCaptionContainer"] {
        color: var(--text-secondary);
    }

    /* Séparateurs */

    hr {
        border-color: var(--border) !important;
        margin-top: 1.5rem;
        margin-bottom: 1.5rem;
    }


    /* =====================================
       BARRE LATERALE
    ===================================== */

    [data-testid="stSidebar"] {
        background: linear-gradient(
            180deg,
            #F0EFF8 0%,
            #E9EFF7 100%
        );
        border-right: 1px solid #E0E3EE;
    }

    [data-testid="stSidebar"] * {
        color: #354158;
    }

    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3 {
        color: #29344B !important;
    }

    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
        color: #68758B !important;
    }

    [data-testid="stSidebar"] hr {
        border-color: rgba(83,99,137,0.16) !important;
    }


    /* =====================================
       NAVIGATION - VRAIS BOUTONS STREAMLIT
    ===================================== */

    /* Espacement entre les éléments de navigation */
    [data-testid="stSidebar"] [data-testid="stButton"] {
        width: 100%;
        margin-bottom: 7px;
    }

    /* Boutons non sélectionnés */
    [data-testid="stSidebar"] [data-testid="stButton"] button[kind="secondary"],
    [data-testid="stSidebar"] [data-testid="stButton"] button[data-testid="stBaseButton-secondary"] {
        width: 100%;
        min-height: 48px;
        display: flex;
        align-items: center;
        justify-content: flex-start;
        text-align: left;
        padding: 0.65rem 0.95rem;

        background: rgba(255, 255, 255, 0.68) !important;
        color: #47546C !important;

        border: 1px solid rgba(104, 117, 150, 0.14) !important;
        border-radius: 11px !important;

        font-size: 14px !important;
        font-weight: 600 !important;
        box-shadow: none !important;

        transition: all 0.2s ease-in-out;
    }

    /* Survol des boutons non sélectionnés */
    [data-testid="stSidebar"] [data-testid="stButton"] button[kind="secondary"]:hover,
    [data-testid="stSidebar"] [data-testid="stButton"] button[data-testid="stBaseButton-secondary"]:hover {
        background: #E4E8F7 !important;
        color: #334366 !important;
        border-color: #C9D1EB !important;
        transform: translateX(3px);
    }

    /* Bouton de la page actuellement sélectionnée */
    [data-testid="stSidebar"] [data-testid="stButton"] button[kind="primary"],
    [data-testid="stSidebar"] [data-testid="stButton"] button[data-testid="stBaseButton-primary"] {
        width: 100%;
        min-height: 48px;
        display: flex;
        align-items: center;
        justify-content: flex-start;
        text-align: left;
        padding: 0.65rem 0.95rem;

        background: linear-gradient(
            135deg,
            #8795CF 0%,
            #7183C4 100%
        ) !important;
        color: #FFFFFF !important;

        border: 1px solid #7183C4 !important;
        border-radius: 11px !important;

        font-size: 14px !important;
        font-weight: 700 !important;
        box-shadow: 0 4px 12px rgba(91, 110, 169, 0.20) !important;

        transition: all 0.2s ease-in-out;
    }

    /* Survol du bouton sélectionné */
    [data-testid="stSidebar"] [data-testid="stButton"] button[kind="primary"]:hover,
    [data-testid="stSidebar"] [data-testid="stButton"] button[data-testid="stBaseButton-primary"]:hover {
        background: #6375B5 !important;
        border-color: #AAB5DF !important;
        box-shadow: 0 5px 15px rgba(91, 110, 169, 0.26) !important;
        transform: translateX(2px);
    }

    /* Texte et icônes à l'intérieur des boutons */
    [data-testid="stSidebar"] [data-testid="stButton"] button p,
    [data-testid="stSidebar"] [data-testid="stButton"] button span {
        color: inherit !important;
        font-weight: inherit !important;
    }

    /* =====================================
       BOUTONS PRINCIPAUX
    ===================================== */

    .stButton button,
    .stFormSubmitButton button {
        background: linear-gradient(
            135deg,
            #8290CA,
            #6F81C0
        );
        color: #FFFFFF !important;
        border: 1px solid #7183C4;
        border-radius: 9px;
        padding: 0.55rem 1rem;
        font-weight: 600;
        transition: all 0.2s ease;
        box-shadow: 0 2px 6px rgba(91, 110, 169, 0.13);
    }

    .stButton button:hover,
    .stFormSubmitButton button:hover {
        background: #6375B5;
        border-color: #6375B5;
        box-shadow: 0 5px 12px rgba(91, 110, 169, 0.20);
        transform: translateY(-1px);
    }

    .stButton button:disabled {
        background: #D9DDE7 !important;
        border-color: #D9DDE7 !important;
        color: #667085 !important;
        box-shadow: none;
        transform: none;
    }


    /* =====================================
       BOUTONS DE LIENS
    ===================================== */

    .stLinkButton a {
        background-color: var(--blue-light);
        color: var(--blue-primary) !important;
        border: 1px solid #BFDBFE;
        border-radius: 9px;
        font-weight: 600;
        transition: all 0.2s ease;
    }

    .stLinkButton a:hover {
        background-color: var(--blue-soft);
        border-color: var(--blue-primary);
        color: var(--blue-hover) !important;
        box-shadow: var(--shadow-hover);
    }


    /* =====================================
       CHAMPS DE SAISIE
    ===================================== */

    [data-baseweb="input"] {
        background-color: #FFFFFF !important;
        border: 1px solid var(--border) !important;
        border-radius: 9px !important;
        transition: all 0.2s ease;
    }

    [data-baseweb="input"]:focus-within {
        border-color: var(--blue-primary) !important;
        box-shadow: 0 0 0 3px rgba(113, 131, 196, 0.16) !important;
    }

    [data-baseweb="textarea"] {
        background-color: #FFFFFF !important;
        border-radius: 9px !important;
    }

    [data-baseweb="textarea"]:focus-within {
        border-color: var(--blue-primary) !important;
        box-shadow: 0 0 0 3px rgba(113, 131, 196, 0.16) !important;
    }

    [data-baseweb="select"] > div {
        background-color: #FFFFFF !important;
        border: 1px solid var(--border) !important;
        border-radius: 9px !important;
    }

    [data-baseweb="select"] > div:focus-within {
        border-color: var(--blue-primary) !important;
        box-shadow: 0 0 0 3px rgba(113, 131, 196, 0.16) !important;
    }

    input, textarea {
        color: var(--text-primary) !important;
    }


    /* =====================================
       CARTES ET CONTENEURS
    ===================================== */

    [data-testid="stVerticalBlockBorderWrapper"] {
        background-color: var(--surface);
        border: 1px solid var(--border);
        border-radius: 14px;
        padding: 15px;
        box-shadow: var(--shadow);
        transition: all 0.2s ease;
    }

    [data-testid="stVerticalBlockBorderWrapper"]:hover {
        border-color: #BFDBFE;
        box-shadow: var(--shadow-hover);
    }


    /* =====================================
       INDICATEURS KPI / METRICS
    ===================================== */

    [data-testid="stMetric"] {
        background-color: #FFFFFF;
        padding: 20px;
        border-radius: 13px;
        border: 1px solid var(--border);
        box-shadow: var(--shadow);
        transition: all 0.2s ease;
    }

    [data-testid="stMetric"]:hover {
        border-color: #BBC5E4;
        box-shadow: var(--shadow-hover);
        transform: translateY(-2px);
    }

    [data-testid="stMetricLabel"] {
        color: var(--text-secondary) !important;
        font-weight: 600 !important;
    }

    [data-testid="stMetricValue"] {
        color: var(--blue-dark) !important;
        font-weight: 800 !important;
    }

    [data-testid="stMetricDelta"] {
        font-weight: 600;
    }


    /* =====================================
       ONGLETS CONNEXION / INSCRIPTION
    ===================================== */

    [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #EFEEF6;
        border-radius: 10px;
        padding: 5px;
    }

    [data-baseweb="tab"] {
        color: var(--text-secondary) !important;
        border-radius: 8px;
        font-weight: 600;
    }

    [data-baseweb="tab"][aria-selected="true"] {
        background-color: #FFFFFF !important;
        color: var(--blue-primary) !important;
        box-shadow: 0 2px 6px rgba(41, 52, 75, 0.08);
    }

    [data-baseweb="tab-highlight"] {
        background-color: var(--blue-primary) !important;
    }


    /* =====================================
       FORMULAIRES
    ===================================== */

    [data-testid="stForm"] {
        background-color: #FFFFFF;
        border: 1px solid var(--border);
        border-radius: 14px;
        padding: 22px;
        box-shadow: var(--shadow);
    }


    /* =====================================
       MESSAGES ET NOTIFICATIONS
    ===================================== */

    [data-testid="stAlert"] {
        border-radius: 10px;
        border: 1px solid var(--border);
    }

    [data-testid="stAlert"] p {
        color: inherit;
    }


    /* =====================================
       CHECKBOX ET RADIO
    ===================================== */

    [data-testid="stCheckbox"] label,
    [data-testid="stRadio"] label {
        color: var(--text-primary) !important;
    }

    [data-testid="stCheckbox"] {
        accent-color: var(--blue-primary);
    }


    /* =====================================
       GRAPHIQUES
    ===================================== */

    [data-testid="stPlotlyChart"] {
        background-color: #FFFFFF;
        border: 1px solid var(--border);
        border-radius: 13px;
        padding: 8px;
        box-shadow: var(--shadow);
    }


    /* =====================================
       TABLEAUX
    ===================================== */

    [data-testid="stDataFrame"] {
        border: 1px solid var(--border);
        border-radius: 10px;
        overflow: hidden;
    }


    /* =====================================
       CARTE FOLIUM
    ===================================== */

    iframe {
        border-radius: 12px;
    }


    /* =====================================
       EXPANDERS
    ===================================== */

    [data-testid="stExpander"] {
        background-color: #FFFFFF;
        border: 1px solid var(--border);
        border-radius: 10px;
    }


    /* =====================================
       RESPONSIVE
    ===================================== */

    @media (max-width: 768px) {

        .block-container {
            padding: 1rem;
        }

        h1 {
            font-size: 1.8rem !important;
        }

        [data-testid="stMetric"] {
            padding: 13px;
        }

    }

    /* Visuel animé de l’écran de connexion */
    .auth-hero {
        min-height: 580px;
        padding: 2.2rem 2.15rem;
        border-radius: 22px;
        background: linear-gradient(145deg, #EEF0FA 0%, #F5F3F8 53%, #E9F3F1 100%);
        border: 1px solid #E4E6F0;
        box-shadow: 0 14px 40px rgba(55, 65, 95, 0.08);
        overflow: hidden;
    }
    .auth-kicker { color:#6374B0; font-size:.78rem; font-weight:750; letter-spacing:.13em; text-transform:uppercase; margin:0 0 .65rem; }
    .auth-hero-title { color:#29344B; font-size:clamp(2rem, 3vw, 2.8rem); line-height:1.12; font-weight:800; letter-spacing:-.045em; margin:0; }
    .auth-hero-copy { color:#5E6B80; font-size:1rem; line-height:1.65; margin-top:.9rem; max-width:34rem; }
    .auth-art { position:relative; height:285px; max-width:470px; margin:1rem auto .25rem; display:flex; align-items:center; justify-content:center; }
    .auth-orbit { position:absolute; width:235px; height:235px; border:1px solid rgba(113,131,196,.24); border-radius:50%; animation:orbit-breathe 5s ease-in-out infinite; }
    .auth-orbit::before, .auth-orbit::after { content:""; position:absolute; border-radius:50%; background:#C8D0EB; }
    .auth-orbit::before { width:10px; height:10px; top:30px; left:28px; }
    .auth-orbit::after { width:7px; height:7px; bottom:27px; right:17px; background:#B8D9D0; }
    .auth-art-core { width:168px; height:168px; display:flex; align-items:center; justify-content:center; border-radius:42% 58% 56% 44% / 47% 43% 57% 53%; background:linear-gradient(145deg,#DCE2F5,#D9ECE6); box-shadow:inset 0 0 0 1px rgba(255,255,255,.78),0 20px 45px rgba(91,110,169,.12); animation:art-float 5.5s ease-in-out infinite; }
    .auth-art-core svg { width:92px; height:92px; }
    .auth-float-card { position:absolute; display:flex; align-items:center; gap:.6rem; padding:.7rem .9rem; color:#3C4A62; font-size:.83rem; font-weight:650; background:rgba(255,255,255,.9); border:1px solid rgba(220,224,237,.95); border-radius:14px; box-shadow:0 9px 24px rgba(55,65,95,.10); animation:card-float 4.2s ease-in-out infinite; }
    .auth-float-card span:first-child { font-size:1.15rem; }
    .auth-float-one { top:43px; left:3px; }
    .auth-float-two { right:0; bottom:45px; animation-delay:-1.8s; }
    .auth-feature-row { display:flex; flex-wrap:wrap; gap:.55rem; margin-top:1.25rem; }
    .auth-feature { color:#52617A; background:rgba(255,255,255,.72); border:1px solid #E0E4EF; border-radius:999px; padding:.42rem .76rem; font-size:.82rem; font-weight:600; }
    .auth-panel-title { margin:.7rem 0 .15rem; color:#29344B; font-size:1.65rem; font-weight:780; }
    .auth-panel-copy { color:#66738A; margin-bottom:1.1rem; }
    .auth-panel-logo { display:flex; align-items:center; gap:.65rem; margin-bottom:.4rem; }
    .auth-panel-logo img { width:43px; height:43px; object-fit:contain; }
    .auth-panel-logo span { color:#35435E; font-size:1.15rem; font-weight:750; }
    @keyframes art-float { 0%,100% { transform:translateY(0) rotate(-2deg); } 50% { transform:translateY(-9px) rotate(2deg); } }
    @keyframes card-float { 0%,100% { transform:translateY(0); } 50% { transform:translateY(-7px); } }
    @keyframes orbit-breathe { 0%,100% { transform:scale(.98); opacity:.75; } 50% { transform:scale(1.04); opacity:1; } }
    @media (prefers-reduced-motion: reduce) { .auth-orbit, .auth-art-core, .auth-float-card { animation:none !important; } }
    @media (max-width: 900px) {
        .auth-hero { min-height:0; padding:1.5rem; }
        .auth-art { height:230px; }
        .auth-art-core { width:140px; height:140px; }
        .auth-orbit { width:205px; height:205px; }
        .auth-float-one { left:0; top:24px; }
        .auth-float-two { right:0; bottom:28px; }
    }

</style>
""", unsafe_allow_html=True)



# ==========================================
# 3. CONNEXION A L'API
# ==========================================

@st.cache_data(ttl=60)
def get_statistics():
    response = requests.get(
        f"{API_URL}/api/stats",
        timeout=10
    )
    response.raise_for_status()
    return response.json()


@st.cache_data(ttl=60)
def get_all_offers():
    response = requests.get(
        f"{API_URL}/api/offres",
        params={"limit": 200, "offset": 0},
        timeout=10
    )
    response.raise_for_status()
    return response.json()


def search_offers(filters, limit, offset):
    response = requests.get(
        f"{API_URL}/api/offres",
        params={
            "q": filters["q"],
            "ville": filters["ville"],
            "secteur": filters["secteur"],
            "type_opportunite": filters["type_opportunite"],
            "limit": limit,
            "offset": offset
        },
        timeout=10
    )
    response.raise_for_status()
    return response.json()


# ==========================================
# RECUPERATION DES ENTREPRISES
# ==========================================

def search_companies(q, ville, secteur, limit, offset):

    response = requests.get(
        f"{API_URL}/api/entreprises",
        params={
            "q": q,
            "ville": ville,
            "secteur": secteur,
            "limit": limit,
            "offset": offset
        },
        timeout=10
    )

    response.raise_for_status()

    return response.json()


# ==========================================
# RECUPERER TOUTES LES ENTREPRISES
# ==========================================

def get_all_companies_for_map(ville="", secteur=""):

    all_companies = []
    limit = 200
    offset = 0

    while True:

        response = requests.get(
            f"{API_URL}/api/entreprises",
            params={
                "ville": ville,
                "secteur": secteur,
                "limit": limit,
                "offset": offset
            },
            timeout=30
        )

        response.raise_for_status()

        data = response.json()

        companies = data.get("entreprises", [])

        all_companies.extend(companies)

        total = data.get("total", len(all_companies))

        offset += limit

        if not companies or len(all_companies) >= total:
            break

    # Garder uniquement les entreprises avec coordonnées
    return [
        company for company in all_companies
        if company.get("latitude") is not None
        and company.get("longitude") is not None
    ]


@st.cache_data(ttl=300)

# ==========================================
# CREATION DE LA CARTE INTERACTIVE FOLIUM
# ==========================================

def create_companies_map(companies):

    # Centre géographique du Maroc
    map_maroc = folium.Map(
        location=[31.7917, -7.0926],
        zoom_start=5,
        tiles="OpenStreetMap",
        control_scale=True
    )

    # Couleurs par secteur
    sector_colors = {
        "agence digitale": "#8B5CF6",
        "analyse de données": "#06B6D4",
        "conseil informatique": "#F97316",
        "cybersécurité": "#EF4444",
        "data science": "#0D9488",
        "développement logiciel": "#6366F1",
        "développement web": "#EC4899",
        "entreprise informatique": "#3B82F6",
        "intelligence artificielle": "#A855F7",
        "marketing digital": "#EAB308",
        "services numériques": "#14B8A6",
        "startup technologique": "#F43F5E",
        "télécommunications": "#64748B"
    }

    # Regroupement des marqueurs proches
    marker_cluster = MarkerCluster(
        name="Entreprises"
    ).add_to(map_maroc)

    # Ajouter chaque entreprise
    for company in companies:

        latitude = company.get("latitude")
        longitude = company.get("longitude")

        if latitude is None or longitude is None:
            continue

        secteur = company.get("secteur") or "Autre"

        couleur = sector_colors.get(
            secteur.lower(),
            "#64748B"
        )

        nom = html.escape(
            str(company.get("nom") or "Entreprise")
        )

        ville = html.escape(
            str(company.get("ville") or "Non précisée")
        )

        adresse = html.escape(
            str(company.get("adresse") or "Non disponible")
        )

        telephone = html.escape(
            str(company.get("telephone") or "Non disponible")
        )

        site = company.get("site_web")

        if site and str(site).startswith(("http://", "https://")):

            site_html = (
                f'<a href="{html.escape(str(site), quote=True)}" '
                f'target="_blank">Visiter le site web</a>'
            )

        else:

            site_html = "Site web non disponible"

        # Contenu de la fenêtre popup
        popup_html = f"""
        <div style="width:230px; font-family:Arial;">
            <h4 style="color:#4F46E5;">{nom}</h4>
            <p><b>Ville :</b> {ville}</p>
            <p><b>Secteur :</b> {html.escape(str(secteur))}</p>
            <p><b>Adresse :</b> {adresse}</p>
            <p><b>Téléphone :</b> {telephone}</p>
            <p>{site_html}</p>
        </div>
        """

        # Marqueur circulaire
        folium.CircleMarker(
            location=[latitude, longitude],
            radius=6,
            color=couleur,
            fill=True,
            fill_color=couleur,
            fill_opacity=0.85,
            weight=1,
            tooltip=f"{nom} - {ville}",
            popup=folium.Popup(
                popup_html,
                max_width=300
            )
        ).add_to(marker_cluster)

    
    # ==========================================
    # LEGENDE DES SECTEURS
    # ==========================================

    legend_items = ""

    for secteur, couleur in sector_colors.items():

        legend_items += f"""
        <div style="
            display:flex;
            align-items:center;
            margin-bottom:7px;
            font-size:12px;
            color:#334155;
        ">
            <span style="
                width:12px;
                height:12px;
                background:{couleur};
                border-radius:50%;
                display:inline-block;
                margin-right:9px;
                border:1px solid #ddd;
            "></span>

            {html.escape(secteur.title())}
        </div>
        """

    legend_html = f"""
    <div style="
        position: fixed;
        bottom: 25px;
        right: 15px;
        width: 235px;
        max-height: 310px;
        overflow-y: auto;
        background-color: white;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 14px;
        z-index: 9999;
        box-shadow: 0 3px 12px rgba(0,0,0,0.20);
        font-family: Arial, sans-serif;
    ">

        <div style="
            font-size:14px;
            font-weight:bold;
            color:#24324a;
            margin-bottom:12px;
            border-bottom:1px solid #e2e8f0;
            padding-bottom:9px;
        ">
            🎨 Légende des secteurs
        </div>

        {legend_items}

    </div>
    """

    map_maroc.get_root().html.add_child(
        folium.Element(legend_html)
    )

    # Contrôle des couches
    folium.LayerControl().add_to(map_maroc)

    return map_maroc



# ==========================================
# AUTHENTIFICATION - INTERFACE UTILISATEUR
# ==========================================

if not st.session_state.access_token:

    import base64

    with open("assests/interngo.png", "rb") as image_file:
        encoded_image = base64.b64encode(image_file.read()).decode()

    col_presentation, col_auth = st.columns([1.08, 0.92], gap="large")

    with col_presentation:
        with st.container(border=True):
            st.markdown(
                """
                <div class="auth-hero">
                    <div class="auth-kicker">InternGo · Maroc</div>
                    <h1 class="auth-hero-title">Votre prochain projet commence ici.</h1>
                    <p class="auth-hero-copy">Explorez les opportunités professionnelles, découvrez des entreprises et avancez vers votre prochain stage ou emploi.</p>
                    <div class="auth-art" aria-hidden="true">
                        <div class="auth-orbit"></div>
                        <div class="auth-art-core">
                            <svg viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg">
                                <rect x="25" y="28" width="70" height="67" rx="15" fill="#fff" stroke="#91A0D0" stroke-width="3"/>
                                <path d="M45 28v-6a7 7 0 0 1 7-7h16a7 7 0 0 1 7 7v6" stroke="#7183C4" stroke-width="4" stroke-linecap="round"/>
                                <path d="M25 53h70M52 53v9h16v-9" stroke="#7183C4" stroke-width="4" stroke-linejoin="round"/>
                                <circle cx="60" cy="77" r="10" fill="#D9ECE6"/>
                                <path d="M43 94c2-9 8-13 17-13s15 4 17 13" stroke="#5F927F" stroke-width="4" stroke-linecap="round"/>
                                <path d="m91 31 3 6 6 3-6 3-3 6-3-6-6-3 6-3 3-6Z" fill="#E6C98A"/>
                            </svg>
                        </div>
                        <div class="auth-float-card auth-float-one"><span>✦</span><span>Des opportunités à explorer</span></div>
                        <div class="auth-float-card auth-float-two"><span>✓</span><span>Un profil, de nouvelles pistes</span></div>
                    </div>
                    <div class="auth-feature-row">
                        <span class="auth-feature">💼 Emploi</span>
                        <span class="auth-feature">🌱 Stage</span>
                        <span class="auth-feature">🏢 Entreprises</span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with col_auth:
        st.markdown(
            f'<div class="auth-panel-logo"><img src="data:image/png;base64,{encoded_image}" alt=""><span>InternGo</span></div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="auth-panel-title">Bienvenue</div><div class="auth-panel-copy">Connectez-vous ou créez votre compte pour continuer.</div>', unsafe_allow_html=True)

        tab_connexion, tab_inscription = st.tabs(
            ["🔐 Connexion", "📝 Inscription"]
        )

        # ----------------------------------
        # CONNEXION
        # ----------------------------------

        with tab_connexion:

            st.subheader("Bienvenue !")
            st.write("Connectez-vous à votre espace personnel.")

            with st.form("form_connexion"):

                email_login = st.text_input("Adresse email")

                password_login = st.text_input(
                    "Mot de passe",
                    type="password"
                )

                submit_login = st.form_submit_button(
                    "Se connecter",
                    use_container_width=True
                )

                if submit_login:

                    if not email_login.strip() or not password_login:
                        st.warning("Veuillez remplir tous les champs.")

                    else:
                        try:
                            response = connecter_utilisateur(
                                email_login.strip(),
                                password_login
                            )

                            if response.status_code == 200:

                                enregistrer_session(response.json())

                                st.success("Connexion réussie !")
                                st.rerun()

                            else:
                                detail = response.json().get(
                                    "detail",
                                    "Erreur de connexion."
                                )
                                st.error(detail)

                        except requests.exceptions.RequestException:
                            st.error(
                                "Impossible de contacter le serveur."
                            )

        # ----------------------------------
        # INSCRIPTION
        # ----------------------------------

        with tab_inscription:

            st.subheader("Créer un compte")
            st.write("Rejoignez notre plateforme gratuitement.")

            with st.form("form_inscription"):

                nom = st.text_input("Nom complet")

                email_register = st.text_input("Adresse email")

                password_register = st.text_input(
                    "Mot de passe",
                    type="password"
                )

                confirm_password = st.text_input(
                    "Confirmer le mot de passe",
                    type="password"
                )

                submit_register = st.form_submit_button(
                    "Créer mon compte",
                    use_container_width=True
                )

                if submit_register:

                    if not nom.strip() or not email_register.strip() or not password_register:
                        st.warning("Veuillez remplir tous les champs.")

                    elif password_register != confirm_password:
                        st.error("Les mots de passe ne correspondent pas.")

                    elif len(password_register.encode("utf-8")) > 72:
                        st.error(
                            "Le mot de passe dépasse la limite autorisée."
                        )

                    else:
                        try:
                            response = inscrire_utilisateur(
                                nom.strip(),
                                email_register.strip(),
                                password_register
                            )

                            if response.status_code == 200:

                                enregistrer_session(response.json())

                                st.success("Compte créé avec succès !")
                                st.rerun()

                            else:
                                detail = response.json().get(
                                    "detail",
                                    "Erreur lors de l'inscription."
                                )
                                st.error(detail)

                        except requests.exceptions.RequestException:
                            st.error(
                                "Impossible de contacter le serveur."
                            )

    st.stop()


# ==========================================
# 4. BARRE LATERALE ET NAVIGATION
# ==========================================

with st.sidebar:
    st.title("💼 Opportunités Maroc")
    st.caption("Plateforme professionnelle marocaine")
    st.divider()

    if st.session_state.utilisateur:

        st.write(
            f"👤 **{st.session_state.utilisateur['nom_complet']}**"
        )

        if st.button("🚪 Déconnexion", use_container_width=True):
            deconnecter_utilisateur()

    st.divider()

    
    # ==========================================
    # NAVIGATION MODERNE PAR BOUTONS
    # ==========================================

    if "page_active" not in st.session_state:
        st.session_state.page_active = "📊 Dashboard"

    pages = [
        ("📊 Dashboard", "nav_dashboard"),
        ("🔎 Recherche d'offres", "nav_offres"),
        ("🏢 Entreprises", "nav_entreprises"),
        ("⭐ Favoris", "nav_favoris"),
        ("📁 Mes candidatures", "nav_candidatures"),
        ("✨ Analyse de CV", "nav_cv"),
    ]

    st.caption("NAVIGATION")

    for nom_page, cle in pages:

        if st.button(
            nom_page,
            key=cle,
            type=(
                "primary"
                if st.session_state.page_active == nom_page
                else "secondary"
            ),
            use_container_width=True
        ):
            st.session_state.page_active = nom_page
            st.rerun()

    page = st.session_state.page_active

    st.divider()

    st.caption("Version 1.1 | 2026")
    st.caption("Maroc • Opportunités professionnelles")

profil = get_mon_profil()

if profil:
    st.success(
        f"Connecté en tant que : {profil['nom_complet']}"
    )

# ==========================================
# 5. PAGE DASHBOARD
# ==========================================

if page == "📊 Dashboard":

    st.title("Tableau de bord")
    st.caption("Un aperçu clair des entreprises, des secteurs et des opportunités collectées au Maroc.")

    try:
        stats = get_statistics()
        offres_data = get_all_offers()
        offres_dashboard = offres_data.get("offres", []) if isinstance(offres_data, dict) else []

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Entreprises",
            f"{stats['total_entreprises']:,}".replace(",", " ")
        )

        col2.metric(
            "Offres collectées",
            f"{stats['total_offres']:,}".replace(",", " ")
        )

        col3.metric(
            "Villes couvertes",
            len(stats["entreprises_par_ville"])
        )

        col4.metric(
            "Secteurs couverts",
            len(stats["entreprises_par_secteur"])
        )

        st.divider()

        st.subheader("Où se concentrent les entreprises ?")
        st.caption("Les villes sont classées de la plus représentée à la moins représentée.")

        palette = ["#2563EB", "#0D9488", "#F59E0B", "#8B5CF6", "#EC4899",
                   "#14B8A6", "#F97316", "#6366F1", "#84CC16", "#06B6D4"]

        villes_df = pd.DataFrame(stats.get("entreprises_par_ville", []))
        if not villes_df.empty:
            villes_df = villes_df.dropna(subset=["ville"])
            villes_df = villes_df[villes_df["ville"].astype(str).str.strip() != ""]
            villes_df["total"] = pd.to_numeric(villes_df["total"], errors="coerce").fillna(0)
            villes_df = villes_df.nlargest(10, "total").sort_values("total", ascending=True)

        secteurs_df = pd.DataFrame(stats.get("entreprises_par_secteur", []))
        if not secteurs_df.empty:
            secteurs_df = secteurs_df.dropna(subset=["secteur"])
            secteurs_df = secteurs_df[secteurs_df["secteur"].astype(str).str.strip() != ""]
            secteurs_df["total"] = pd.to_numeric(secteurs_df["total"], errors="coerce").fillna(0)
            secteurs_df = secteurs_df.nlargest(10, "total").sort_values("total", ascending=True)

        col_graph1, col_graph2 = st.columns(2, gap="large")

        with col_graph1:
            st.markdown("#### Entreprises par ville")
            st.caption("Top 10 des villes · nombre d’entreprises")
            if not villes_df.empty:
                fig_villes = px.bar(
                    villes_df, x="total", y="ville", orientation="h", color="ville",
                    color_discrete_sequence=palette, text="total",
                    labels={"ville": "Ville", "total": "Entreprises"},
                )
                fig_villes.update_traces(
                    texttemplate="%{x:.0f}", textposition="outside", cliponaxis=False,
                    hovertemplate="%{y}<br><b>%{x:.0f}</b> entreprises<extra></extra>",
                )
                fig_villes.update_layout(
                    height=390, showlegend=False, bargap=0.28,
                    margin=dict(l=8, r=32, t=8, b=8),
                    plot_bgcolor="white", paper_bgcolor="white",
                    xaxis=dict(title=None, showgrid=True, gridcolor="#E8EEF5", zeroline=False),
                    yaxis=dict(title=None, showgrid=False, automargin=True),
                    font=dict(color="#334155", size=12),
                )
                st.plotly_chart(fig_villes, use_container_width=True, config={"displayModeBar": False})
            else:
                st.info("Aucune donnée de ville disponible.")

        with col_graph2:
            st.markdown("#### Entreprises par secteur")
            st.caption("Top 10 des secteurs · nombre d’entreprises")
            if not secteurs_df.empty:
                fig_secteurs = px.bar(
                    secteurs_df, x="total", y="secteur", orientation="h", color="secteur",
                    color_discrete_sequence=palette, text="total",
                    labels={"secteur": "Secteur", "total": "Entreprises"},
                )
                fig_secteurs.update_traces(
                    texttemplate="%{x:.0f}", textposition="outside", cliponaxis=False,
                    hovertemplate="%{y}<br><b>%{x:.0f}</b> entreprises<extra></extra>",
                )
                fig_secteurs.update_layout(
                    height=390, showlegend=False, bargap=0.28,
                    margin=dict(l=8, r=32, t=8, b=8),
                    plot_bgcolor="white", paper_bgcolor="white",
                    xaxis=dict(title=None, showgrid=True, gridcolor="#E8EEF5", zeroline=False),
                    yaxis=dict(title=None, showgrid=False, automargin=True),
                    font=dict(color="#334155", size=12),
                )
                st.plotly_chart(fig_secteurs, use_container_width=True, config={"displayModeBar": False})
            else:
                st.info("Aucune donnée de secteur disponible.")

        st.divider()
        st.subheader("Les opportunités collectées")
        col_types, col_lecture = st.columns([1, 1], gap="large")

        types_df = pd.DataFrame([
            {"type": str(offre.get("type_opportunite") or "Non précisé").strip().capitalize(), "total": 1}
            for offre in offres_dashboard
        ])
        if not types_df.empty:
            types_df = types_df.groupby("type", as_index=False)["total"].sum()

        with col_types:
            st.markdown("#### Emploi et stages")
            st.caption("Répartition des offres présentes sur la plateforme")
            if not types_df.empty:
                fig_types = px.pie(
                    types_df, names="type", values="total", hole=0.62,
                    color="type", color_discrete_map={"Emploi": "#2563EB", "Stage": "#14B8A6", "Non précisé": "#94A3B8"},
                )
                fig_types.update_traces(
                    textposition="inside", textinfo="percent+label",
                    hovertemplate="%{label}<br><b>%{value}</b> offres (%{percent})<extra></extra>",
                    marker=dict(line=dict(color="white", width=3)),
                )
                fig_types.update_layout(
                    height=300, showlegend=False, margin=dict(l=10, r=10, t=8, b=8),
                    paper_bgcolor="white", font=dict(color="#334155", size=12),
                )
                st.plotly_chart(fig_types, use_container_width=True, config={"displayModeBar": False})
            else:
                st.info("Aucune offre collectée pour le moment.")

        with col_lecture:
            st.markdown("#### Lecture rapide")
            ville_top = villes_df.sort_values("total", ascending=False).iloc[0] if not villes_df.empty else None
            secteur_top = secteurs_df.sort_values("total", ascending=False).iloc[0] if not secteurs_df.empty else None
            if ville_top is not None:
                st.metric("Ville avec le plus d’entreprises", str(ville_top["ville"]))
                st.caption(f"{int(ville_top['total'])} entreprises recensées")
            if secteur_top is not None:
                st.metric("Secteur le plus représenté", str(secteur_top["secteur"]).capitalize())
                st.caption(f"{int(secteur_top['total'])} entreprises recensées")
            st.caption("Les graphiques résument les données actuellement collectées. Les classements affichent les 10 premières catégories.")

        st.success("Données chargées depuis la base SQLite via l’API FastAPI.")

    except requests.exceptions.RequestException:
        st.error(
            "Impossible de contacter le Backend FastAPI. "
            "Vérifiez que le serveur est démarré."
        )


# ==========================================
# 6. PAGE RECHERCHE D'OFFRES
# ==========================================

elif page == "🔎 Recherche d'offres":

    st.title("🔎 Recherche d'opportunités")

    st.write(
        "Découvrez les offres d'emploi et de stage "
        "dans les principales villes du Maroc."
    )

    st.divider()

    try:
        
        # Récupération des statistiques des entreprises
        stats = get_statistics()

        # Les 10 villes provenant de la table entreprises
        villes = sorted([
            item["ville"]
            for item in stats["entreprises_par_ville"]
        ])

        # Les 13 secteurs provenant de la table entreprises
        secteurs = sorted([
            item["secteur"]
            for item in stats["entreprises_par_secteur"]
        ])

        # Les types d'opportunités provenant de la table offres
        all_data = get_all_offers()
        all_offers = all_data.get("offres", [])

        types = sorted({
            o["type_opportunite"]
            for o in all_offers
            if o.get("type_opportunite")
        })


        # Formulaire de recherche
        st.subheader("Trouver une opportunité")

        with st.form("search_form"):

            recherche = st.text_input(
                "Mot-clé",
                placeholder="Ex : Développeur Python, Data Analyst...",
                value=st.session_state.active_filters["q"]
            )

            col1, col2, col3 = st.columns(3)

            with col1:
                ville = st.selectbox(
                    "Ville",
                    ["Toutes les villes"] + villes,
                    index=(
                        ["Toutes les villes"] + villes
                    ).index(
                        st.session_state.active_filters["ville"]
                    ) if st.session_state.active_filters["ville"]
                    in villes else 0
                )

            with col2:
                secteur = st.selectbox(
                    "Secteur",
                    ["Tous les secteurs"] + secteurs,
                    index=(
                        ["Tous les secteurs"] + secteurs
                    ).index(
                        st.session_state.active_filters["secteur"]
                    ) if st.session_state.active_filters["secteur"]
                    in secteurs else 0
                )

            with col3:
                type_opp = st.selectbox(
                    "Type d'opportunité",
                    ["Tous les types"] + types,
                    index=(
                        ["Tous les types"] + types
                    ).index(
                        st.session_state.active_filters["type_opportunite"]
                    ) if st.session_state.active_filters["type_opportunite"]
                    in types else 0
                )

            rechercher = st.form_submit_button(
                "🔍 Rechercher",
                use_container_width=True
            )

            if rechercher:
                st.session_state.active_filters = {
                    "q": recherche.strip(),
                    "ville": (
                        "" if ville == "Toutes les villes" else ville
                    ),
                    "secteur": (
                        "" if secteur == "Tous les secteurs" else secteur
                    ),
                    "type_opportunite": (
                        "" if type_opp == "Tous les types" else type_opp
                    )
                }

                st.session_state.page_offset = 0

        # Bouton de réinitialisation
        if st.button("↺ Réinitialiser les filtres"):
            st.session_state.active_filters = {
                "q": "",
                "ville": "",
                "secteur": "",
                "type_opportunite": ""
            }
            st.session_state.page_offset = 0
            st.rerun()

        st.divider()

        # Récupération des résultats filtrés
        filters = st.session_state.active_filters

        result = search_offers(
            filters,
            PAGE_SIZE,
            st.session_state.page_offset
        )

        offres = result.get("offres", [])
        total = result.get("total", 0)

        
        
        # ======================================
        # RÉSULTATS DE RECHERCHE
        # ======================================

        st.subheader("💼 Opportunités disponibles")

        st.write(f"**{total} opportunité(s)** trouvée(s)")

        if total == 0:
            st.info(
                "Aucune offre ne correspond à votre recherche. "
                "Essayez de modifier les filtres."
            )

        else:
            for index, offre in enumerate(offres):

                reference_id = offre.get("offer_id")

                # ----------------------------------
                # Préparation des informations
                # ----------------------------------

                titre_original = offre.get("titre_poste") or "Titre non disponible"

                # Extraire une référence du début du titre
                match_reference = re.match(
                    r"^\s*(\d{4}-\d+)\s*[-–]\s*",
                    titre_original
                )

                if match_reference:
                    reference_affichee = match_reference.group(1)
                    titre = titre_original[match_reference.end():].strip()
                else:
                    reference_affichee = None
                    titre = titre_original

                entreprise = (
                    offre.get("nom_entreprise_source")
                    or "Entreprise non précisée"
                )

                ville = offre.get("ville") or "Non précisée"
                type_opportunite = offre.get("type_opportunite") or "Non précisé"
                secteur = offre.get("secteur") or "Non précisé"
                type_contrat = offre.get("type_contrat") or "Non précisé"

                # Nettoyage de la description HTML
                description_brute = offre.get("description") or ""

                description_propre = html.unescape(
                    re.sub(r"<[^>]*>", " ", description_brute)
                )

                description_propre = re.sub(
                    r"\s+", " ", description_propre
                ).strip()

                # ----------------------------------
                # CARTE DE L'OFFRE
                # ----------------------------------

                with st.container(border=True):

                    # En-tête
                    st.markdown(f"### {titre}")

                    if reference_affichee:
                        st.caption(f"Référence de l'offre : {reference_affichee}")

                    st.markdown(f"**🏢 {entreprise}**")

                    st.divider()

                    # Informations principales
                    col1, col2, col3 = st.columns(3)

                    with col1:
                        st.markdown("📍 **Ville**")
                        st.write(ville)

                    with col2:
                        st.markdown("💼 **Opportunité**")
                        st.write(type_opportunite)

                    with col3:
                        st.markdown("📂 **Secteur**")
                        st.write(secteur)

                    # Contrat
                    st.caption(f"📄 Type de contrat : {type_contrat}")

                    # Description
                    if description_propre:

                        st.markdown("**Description du poste**")

                        description_courte = description_propre[:450]

                        if len(description_propre) > 450:
                            description_courte += "..."

                        st.write(description_courte)

                    # Source et vérification
                    source = offre.get("source") or "Non précisée"
                    statut = (offre.get("statut_verification") or "").lower()

                    st.caption(f"Source : {source}")

                    if statut == "vérifiée":
                        st.success("✓ Offre vérifiée")
                    else:
                        st.warning(
                            "⚠️ Offre à vérifier : consultez la source "
                            "avant de postuler."
                        )

                    # ----------------------------------
                    # LIEN DE CANDIDATURE
                    # ----------------------------------

                    url = (
                        offre.get("url_candidature")
                        or offre.get("url_offre")
                    )

                    if url:
                        st.link_button(
                            "Consulter l'offre / Postuler ↗",
                            url,
                            use_container_width=True
                        )
                    else:
                        st.caption(
                            "Aucun lien externe disponible pour cette offre."
                        )

                    # ----------------------------------
                    # PRÉPARATION DE L'EMAIL
                    # ----------------------------------

                    with st.expander("✉️ Préparer ma candidature par e-mail"):

                        email_recruteur = st.text_input(
                            "Adresse e-mail du recruteur",
                            key=f"email_recruteur_{reference_id}_{index}"
                        )

                        utilisateur = (
                            st.session_state.get("utilisateur") or {}
                        )

                        nom_candidat = (
                            utilisateur.get("nom_complet") or "Votre nom"
                        )

                        objet = f"Candidature au poste de {titre}"

                        message = f"""Madame, Monsieur,

Je me permets de vous adresser ma candidature pour le poste de {titre} au sein de votre entreprise {entreprise}.

Actuellement à la recherche d'une opportunité professionnelle, je serais ravie de pouvoir mettre mes compétences et ma motivation au service de votre équipe.

Vous trouverez ci-joints mon CV ainsi que ma lettre de motivation.

Je reste à votre disposition pour tout complément d'information ou un éventuel entretien.

Je vous remercie pour votre attention.

Cordialement,
{nom_candidat}"""

                        objet_final = st.text_input(
                            "Objet de l'e-mail",
                            value=objet,
                            key=f"objet_email_{reference_id}_{index}"
                        )

                        message_final = st.text_area(
                            "Votre message",
                            value=message,
                            height=250,
                            key=f"corps_email_{reference_id}_{index}"
                        )

                        if email_recruteur.strip():

                            lien_mail = (
                                "https://mail.google.com/mail/?view=cm"
                                f"&to={quote(email_recruteur.strip())}"
                                f"&su={quote(objet_final)}"
                                f"&body={quote(message_final)}"
                            )

                            st.link_button(
                                "📧 Ouvrir Gmail",
                                lien_mail,
                                use_container_width=True
                            )

                        else:
                            st.info(
                                "Saisissez l'adresse e-mail du recruteur "
                                "pour ouvrir Gmail."
                            )

                        st.caption(
                            "Pensez à joindre votre CV et votre lettre "
                            "de motivation manuellement avant l'envoi."
                        )

                        st.divider()

                        if st.button(
                            "✅ J'ai envoyé ma candidature",
                            key=f"confirmer_envoi_{reference_id}_{index}",
                            use_container_width=True
                        ):

                            if not email_recruteur.strip():

                                st.warning(
                                    "Veuillez saisir l'adresse e-mail du recruteur."
                                )

                            else:
                                try:
                                    candidature_data = {
                                        "offer_id": reference_id,
                                        "entreprise_id": offre.get("entreprise_id"),
                                        "nom_candidat": nom_candidat,
                                        "date_candidature": date.today().isoformat(),
                                        "statut": "Candidature envoyée",
                                        "notes": (
                                            "Candidature envoyée par e-mail à : "
                                            f"{email_recruteur.strip()}"
                                        )
                                    }

                                    ajouter_candidature_api(candidature_data)

                                    st.success(
                                        "🎉 Candidature enregistrée "
                                        "dans Mes candidatures !"
                                    )

                                except requests.exceptions.RequestException:
                                    st.error(
                                        "Erreur lors de l'enregistrement "
                                        "de la candidature."
                                    )

                    # ----------------------------------
                    # FAVORIS
                    # ----------------------------------

                    if reference_id:

                        if st.button(
                            "⭐ Ajouter aux favoris",
                            key=f"favori_offre_{reference_id}_{index}",
                            use_container_width=True
                        ):

                            try:
                                ajouter_favori_api(
                                    "offre",
                                    reference_id
                                )

                                st.success("⭐ Offre ajoutée aux favoris !")

                            except requests.exceptions.HTTPError as e:

                                if (
                                    e.response is not None
                                    and e.response.status_code == 409
                                ):
                                    st.warning(
                                        "Cette offre est déjà dans vos favoris."
                                    )
                                else:
                                    st.error(
                                        "Impossible d'ajouter cette offre "
                                        "aux favoris."
                                    )

                            except requests.exceptions.RequestException:
                                st.error(
                                    "Erreur de connexion au serveur."
                                )

                    else:
                        st.warning(
                            "Identifiant de l'offre introuvable."
                        )


            # Pagination
            st.divider()

            total_pages = math.ceil(total / PAGE_SIZE)
            current_page = (
                st.session_state.page_offset // PAGE_SIZE
            ) + 1

            st.caption(
                f"Page {current_page} sur {total_pages}"
            )

            col_prev, col_next = st.columns(2)

            with col_prev:
                if st.button(
                    "⬅️ Précédent",
                    disabled=current_page <= 1,
                    use_container_width=True
                ):
                    st.session_state.page_offset -= PAGE_SIZE
                    st.rerun()

            with col_next:
                if st.button(
                    "Suivant ➡️",
                    disabled=current_page >= total_pages,
                    use_container_width=True
                ):
                    st.session_state.page_offset += PAGE_SIZE
                    st.rerun()

    except requests.exceptions.RequestException:
        st.error(
            "Impossible de récupérer les offres. "
            "Vérifiez que le serveur FastAPI fonctionne."
        )

    except Exception as e:
        st.error(f"Erreur : {e}")




# ==========================================
# 7. PAGE ENTREPRISES
# ==========================================

elif page == "🏢 Entreprises":

    st.title("🏢 Annuaire des entreprises")

    st.write(
        "Découvrez les entreprises présentes "
        "dans les principales villes du Maroc."
    )

    st.divider()

    try:

        stats = get_statistics()

        villes = sorted([
            item["ville"]
            for item in stats["entreprises_par_ville"]
        ])

        secteurs = sorted([
            item["secteur"]
            for item in stats["entreprises_par_secteur"]
        ])

        # ==========================================
        # RECHERCHE
        # ==========================================

        with st.form("company_search_form"):

            q = st.text_input(
                "Rechercher une entreprise",
                placeholder="Ex : entreprise, agence digitale..."
            )

            col1, col2 = st.columns(2)

            with col1:

                ville = st.selectbox(
                    "Ville",
                    ["Toutes les villes"] + villes
                )

            with col2:

                secteur = st.selectbox(
                    "Secteur",
                    ["Tous les secteurs"] + secteurs
                )

            rechercher = st.form_submit_button(
                "🔍 Rechercher",
                use_container_width=True
            )

        # ==========================================
        # INITIALISATION DES FILTRES
        # ==========================================

        if "company_filters" not in st.session_state:

            st.session_state.company_filters = {
                "q": "",
                "ville": "",
                "secteur": ""
            }

        if "company_offset" not in st.session_state:

            st.session_state.company_offset = 0

        # ==========================================
        # APPLICATION DES FILTRES
        # ==========================================

        if rechercher:

            st.session_state.company_filters = {
                "q": q.strip(),
                "ville": (
                    "" if ville == "Toutes les villes"
                    else ville
                ),
                "secteur": (
                    "" if secteur == "Tous les secteurs"
                    else secteur
                )
            }

            st.session_state.company_offset = 0

        # ==========================================
        # RECHERCHE DANS L'API
        # ==========================================

        filters = st.session_state.company_filters

        result = search_companies(
            filters["q"],
            filters["ville"],
            filters["secteur"],
            12,
            st.session_state.company_offset
        )

        # ==========================================
        # RÉCUPÉRATION DES FAVORIS
        # UNE SEULE FOIS
        # ==========================================

        favoris_actuels = get_favoris()

        entreprises_favorites = {
            f["reference_id"]
            for f in favoris_actuels
            if f["type_favori"] == "entreprise"
        }

        # ==========================================
        # CARTE INTERACTIVE DES ENTREPRISES
        # ==========================================

        st.divider()
        st.subheader("🗺️ Localisation des entreprises")

        st.caption(
            "Explorez les entreprises sur la carte du Maroc. "
            "Cliquez sur un marqueur pour consulter ses informations."
        )

        with st.spinner("Chargement des entreprises sur la carte..."):

            entreprises_carte = get_all_companies_for_map(
                ville=filters["ville"],
                secteur=filters["secteur"]
            )

        if entreprises_carte:

            st.success(
                f"{len(entreprises_carte)} entreprise(s) "
                "géolocalisée(s) affichée(s) sur la carte."
            )

            carte = create_companies_map(entreprises_carte)

            st_folium(
                carte,
                width=None,
                height=600,
                returned_objects=[]
            )

        else:

            st.info(
                "Aucune entreprise géolocalisée pour ces filtres."
            )

        st.divider()

        # ==========================================
        # LISTE DES ENTREPRISES
        # ==========================================

        entreprises = result.get("entreprises", [])

        total = result.get("total", 0)

        st.divider()

        st.subheader("Résultats")

        st.write(
            f"**{total} entreprise(s)** trouvée(s)"
        )

        if total == 0:

            st.info(
                "Aucune entreprise ne correspond "
                "à votre recherche."
            )

        else:

            # Affichage en deux colonnes
            for i in range(0, len(entreprises), 2):

                col1, col2 = st.columns(2)

                for col, entreprise in zip(
                    [col1, col2],
                    entreprises[i:i + 2]
                ):

                    with col:

                        with st.container(border=True):

                            # Nom
                            st.markdown(
                                f"### 🏢 {entreprise.get('nom') or 'Entreprise'}"
                            )

                            # Secteur
                            st.caption(
                                entreprise.get("secteur")
                                or "Secteur non précisé"
                            )

                            # Ville
                            st.write(
                                "📍 "
                                + (
                                    entreprise.get("ville")
                                    or "Ville non précisée"
                                )
                            )

                            # Adresse
                            if entreprise.get("adresse"):

                                st.write(
                                    "📌 "
                                    + entreprise["adresse"]
                                )

                            # Téléphone
                            if entreprise.get("telephone"):

                                st.write(
                                    "📞 "
                                    + entreprise["telephone"]
                                )

                            # Note Google
                            if entreprise.get("note_google"):

                                st.write(
                                    "⭐ Note Google : "
                                    + str(entreprise["note_google"])
                                )

                            # ==========================================
                            # AJOUT AUX FAVORIS
                            # ==========================================

                            company_id = entreprise.get("company_id")

                            if not company_id:

                                st.warning(
                                    "Identifiant de l'entreprise introuvable."
                                )

                            elif company_id in entreprises_favorites:

                                st.button(
                                    "⭐ Déjà dans vos favoris",
                                    key=f"favori_entreprise_{company_id}",
                                    use_container_width=True,
                                    disabled=True
                                )

                            else:

                                if st.button(
                                    "⭐ Ajouter aux favoris",
                                    key=f"favori_entreprise_{company_id}",
                                    use_container_width=True
                                ):

                                    try:

                                        ajouter_favori_api(
                                            "entreprise",
                                            company_id
                                        )

                                        st.success(
                                            "Entreprise ajoutée aux favoris !"
                                        )

                                        st.rerun()

                                    except requests.exceptions.HTTPError as e:

                                        if (
                                            e.response is not None
                                            and e.response.status_code == 409
                                        ):

                                            st.warning(
                                                "Cette entreprise est déjà "
                                                "dans vos favoris."
                                            )

                                        else:

                                            st.error(
                                                "Impossible d'ajouter "
                                                "cette entreprise aux favoris."
                                            )

                                    except requests.exceptions.RequestException:

                                        st.error(
                                            "Erreur de connexion au serveur."
                                        )

                            # ==========================================
                            # LIENS DE L'ENTREPRISE
                            # ==========================================

                            col_web, col_maps = st.columns(2)

                            with col_web:

                                if entreprise.get("site_web"):

                                    st.link_button(
                                        "🌐 Site web",
                                        entreprise["site_web"],
                                        use_container_width=True
                                    )

                            with col_maps:

                                if entreprise.get("google_maps"):

                                    st.link_button(
                                        "📍 Google Maps",
                                        entreprise["google_maps"],
                                        use_container_width=True
                                    )

            # ==========================================
            # PAGINATION
            # ==========================================

            st.divider()

            total_pages = max(
                1,
                (total + 11) // 12
            )

            current_page = (
                st.session_state.company_offset // 12
            ) + 1

            st.caption(
                f"Page {current_page} sur {total_pages}"
            )

            col_prev, col_next = st.columns(2)

            with col_prev:

                if st.button(
                    "⬅️ Précédent",
                    disabled=current_page <= 1,
                    use_container_width=True
                ):

                    st.session_state.company_offset -= 12

                    st.rerun()

            with col_next:

                if st.button(
                    "Suivant ➡️",
                    disabled=current_page >= total_pages,
                    use_container_width=True
                ):

                    st.session_state.company_offset += 12

                    st.rerun()

    except requests.exceptions.RequestException as e:

        st.error(
            "Impossible de contacter FastAPI. "
            "Vérifiez que le Backend fonctionne."
        )

        st.caption(str(e))

    except Exception as e:

        st.error(f"Erreur : {e}")



# ==========================================
# 8. PAGE FAVORIS
# ==========================================

elif page == "⭐ Favoris":

    st.title("⭐ Mes favoris")

    st.write(
        "Retrouvez séparément les offres et les entreprises "
        "que vous avez enregistrées."
    )

    st.divider()

    try:
        # Récupérer les favoris de l'utilisateur connecté
        favoris = get_favoris()

        # Séparer les offres et les entreprises
        offres_favorites = [
            favori for favori in favoris
            if favori.get("type_favori") == "offre"
        ]

        entreprises_favorites = [
            favori for favori in favoris
            if favori.get("type_favori") == "entreprise"
        ]

        total_favoris = len(favoris)
        total_offres = len(offres_favorites)
        total_entreprises = len(entreprises_favorites)

        # Indicateurs
        col1, col2, col3 = st.columns(3)
        col1.metric("Total favoris", total_favoris)
        col2.metric("💼 Offres", total_offres)
        col3.metric("🏢 Entreprises", total_entreprises)

        st.divider()

        if not favoris:
            st.info(
                "Vous n'avez pas encore ajouté de favoris. "
                "Enregistrez une offre ou une entreprise pour la retrouver ici."
            )

        else:
            # ==========================================
            # SECTION 1 : OFFRES FAVORITES
            # ==========================================

            st.subheader(f"💼 Mes offres favorites ({total_offres})")

            if not offres_favorites:
                st.info("Vous n'avez pas encore ajouté d'offres aux favoris.")

            else:
                # Charger les offres uniquement si nécessaire
                offres_dict = get_offres_pour_favoris()

                for favori in offres_favorites:
                    with st.container(border=True):
                        col_info, col_action = st.columns([5, 1])

                        with col_info:
                            offre = offres_dict.get(favori["reference_id"])

                            if offre:
                                st.markdown(
                                    f"### 💼 {offre.get('titre_poste') or 'Titre non disponible'}"
                                )

                                nom_entreprise = (
                                    offre.get("nom_entreprise_source")
                                    or "Entreprise non renseignée"
                                )
                                st.write(f"🏢 **{nom_entreprise}**")

                                col_ville, col_secteur, col_type = st.columns(3)

                                col_ville.write(
                                    f"📍 {offre.get('ville') or 'Non précisée'}"
                                )
                                col_secteur.write(
                                    f"📊 {offre.get('secteur') or 'Non précisé'}"
                                )
                                col_type.write(
                                    f"💼 {offre.get('type_opportunite') or 'Non précisé'}"
                                )

                                date_publication = offre.get("date_publication")
                                if date_publication:
                                    st.caption(
                                        f"📅 Publiée le : {date_publication}"
                                    )

                                description = offre.get("description") or ""
                                description = re.sub(r"<[^>]+>", " ", description)
                                description = re.sub(r"\s+", " ", description).strip()

                                if description:
                                    st.write(
                                        description[:350]
                                        + ("..." if len(description) > 350 else "")
                                    )

                                url_offre = (
                                    offre.get("url_candidature")
                                    or offre.get("url_offre")
                                )
                                if isinstance(url_offre, str) and url_offre.startswith(
                                    ("http://", "https://")
                                ):
                                    st.link_button(
                                        "Consulter l'offre ↗",
                                        url_offre
                                    )
                            else:
                                st.warning(
                                    "Cette offre n'existe plus ou "
                                    "n'est plus disponible."
                                )

                            st.caption(
                                f"Ajouté aux favoris le : {favori.get('date_ajout', 'Date inconnue')}"
                            )

                        with col_action:
                            if st.button(
                                "🗑️ Supprimer",
                                key=f"supprimer_offre_{favori['favori_id']}",
                                use_container_width=True
                            ):
                                try:
                                    supprimer_favori_api(favori["favori_id"])
                                    st.success("Offre supprimée des favoris.")
                                    st.rerun()
                                except requests.exceptions.RequestException:
                                    st.error("Impossible de supprimer cette offre.")

            # ==========================================
            # SECTION 2 : ENTREPRISES FAVORITES
            # ==========================================

            st.divider()
            st.subheader(
                f"🏢 Mes entreprises favorites ({total_entreprises})"
            )

            if not entreprises_favorites:
                st.info(
                    "Vous n'avez pas encore ajouté d'entreprises aux favoris."
                )

            else:
                # Charger les entreprises uniquement si nécessaire
                entreprises_dict = get_entreprises_pour_favoris()

                for favori in entreprises_favorites:
                    with st.container(border=True):
                        col_info, col_action = st.columns([5, 1])

                        with col_info:
                            entreprise = entreprises_dict.get(
                                favori["reference_id"]
                            )

                            if entreprise:
                                st.markdown(
                                    f"### 🏢 {entreprise.get('nom') or 'Entreprise sans nom'}"
                                )

                                st.caption(
                                    entreprise.get("secteur")
                                    or "Secteur non précisé"
                                )

                                col_ville, col_note = st.columns(2)

                                with col_ville:
                                    st.write(
                                        f"📍 **Ville :** "
                                        f"{entreprise.get('ville') or 'Non précisée'}"
                                    )

                                with col_note:
                                    note = entreprise.get("note_google")
                                    note_affichee = (
                                        note if note is not None
                                        else "Non disponible"
                                    )
                                    st.write(
                                        f"⭐ **Note Google :** {note_affichee}"
                                    )

                                if entreprise.get("adresse"):
                                    st.write(
                                        f"📌 **Adresse :** {entreprise['adresse']}"
                                    )

                                if entreprise.get("telephone"):
                                    st.write(
                                        f"📞 **Téléphone :** {entreprise['telephone']}"
                                    )

                                col_site, col_maps = st.columns(2)

                                with col_site:
                                    site = entreprise.get("site_web")
                                    if isinstance(site, str) and site.startswith(
                                        ("http://", "https://")
                                    ):
                                        st.link_button(
                                            "🌐 Visiter le site web",
                                            site,
                                            use_container_width=True
                                        )

                                with col_maps:
                                    maps = entreprise.get("google_maps")
                                    if isinstance(maps, str) and maps.startswith(
                                        ("http://", "https://")
                                    ):
                                        st.link_button(
                                            "📍 Voir sur Google Maps",
                                            maps,
                                            use_container_width=True
                                        )
                            else:
                                st.warning(
                                    "Cette entreprise n'existe plus ou "
                                    "n'est plus disponible dans l'annuaire."
                                )

                            st.caption(
                                f"Ajouté aux favoris le : {favori.get('date_ajout', 'Date inconnue')}"
                            )

                        with col_action:
                            if st.button(
                                "🗑️ Supprimer",
                                key=f"supprimer_entreprise_{favori['favori_id']}",
                                use_container_width=True
                            ):
                                try:
                                    supprimer_favori_api(favori["favori_id"])
                                    st.success("Entreprise supprimée des favoris.")
                                    st.rerun()
                                except requests.exceptions.RequestException:
                                    st.error(
                                        "Impossible de supprimer cette entreprise."
                                    )

    except requests.exceptions.RequestException as e:
        st.error(
            "Impossible de récupérer vos favoris ou leurs détails. "
            "Vérifiez que le backend fonctionne."
        )
        st.caption(str(e))

# ==========================================
# 9. CANDIDATURES
# ==========================================

elif page == "📁 Mes candidatures":

    st.title("📁 Mes candidatures")
    if st.session_state.get("message_candidature"):
        st.success(st.session_state.message_candidature)
        st.session_state.message_candidature = None
    st.caption("Organisez et suivez toutes vos démarches professionnelles.")

    # Récupération des candidatures
    try:
        candidatures = get_candidatures()

    except requests.exceptions.RequestException as e:
        st.error(f"Impossible de récupérer les candidatures : {e}")
        candidatures = []

    # Statistiques
    total = len(candidatures)

    envoyees = sum(
        1 for c in candidatures
        if c.get("statut") == "Candidature envoyée"
    )

    entretiens = sum(
        1 for c in candidatures
        if c.get("statut") == "Entretien prévu"
    )

    acceptees = sum(
        1 for c in candidatures
        if c.get("statut") == "Acceptée"
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total", total)
    col2.metric("Envoyées", envoyees)
    col3.metric("Entretiens", entretiens)
    col4.metric("Acceptées", acceptees)

    st.divider()
    if "candidature_form_version" not in st.session_state:
        st.session_state.candidature_form_version = 0

    if st.session_state.get("candidature_success"):
        st.success("Candidature enregistrée avec succès !")
        st.session_state.candidature_success = False
    
    # Ajouter une nouvelle candidature
    with st.expander("➕ Ajouter une candidature", expanded=False):

        version = st.session_state.candidature_form_version

        with st.form(f"form_ajouter_candidature_{version}"):

            nom_candidat = st.text_input(
                "Nom du poste ou de la candidature",
                placeholder="Exemple : Développeur Python",
                key=f"nom_candidat_{version}"
            )

            date_candidature = st.date_input(
                "Date de candidature",
                value=None,
                key=f"date_candidature_{version}"
            )

            statut = st.selectbox(
                "Statut",
                [
                    "À préparer",
                    "Candidature envoyée",
                    "En attente de réponse",
                    "Entretien prévu",
                    "Acceptée",
                    "Refusée",
                    "Relance nécessaire",
                    "Archivée"
                ],
                key=f"statut_{version}"
            )

            date_relance = st.date_input(
                "Date de relance (facultative)",
                value=None,
                key=f"date_relance_{version}"
            )

            prochaine_action = st.text_input(
                "Prochaine action",
                placeholder="Exemple : Envoyer mon CV",
                key=f"prochaine_action_{version}"
            )

            notes = st.text_area(
                "Notes",
                placeholder="Informations complémentaires...",
                key=f"notes_{version}"
            )

            envoyer = st.form_submit_button(
                "Enregistrer la candidature",
                use_container_width=True
            )

            if envoyer:

                if not nom_candidat.strip():
                    st.error("Veuillez saisir le nom du poste.")

                else:

                    data = {
                        "nom_candidat": nom_candidat.strip(),
                        "date_candidature": (
                            date_candidature.isoformat()
                            if date_candidature else None
                        ),
                        "statut": statut,
                        "date_relance": (
                            date_relance.isoformat()
                            if date_relance else None
                        ),
                        "prochaine_action": prochaine_action.strip() or None,
                        "notes": notes.strip() or None
                    }

                    try:
                        ajouter_candidature_api(data)

                        st.session_state.candidature_form_version += 1
                        st.session_state.candidature_success = True

                        st.rerun()

                    except requests.exceptions.RequestException as e:
                        st.error(f"Erreur lors de l'enregistrement : {e}")

    # Liste des candidatures
    st.subheader("Mes démarches")
        # Récupérer les offres pour retrouver les titres des postes
    try:
        donnees_offres = get_all_offers()

        liste_offres = (
            donnees_offres.get("offres", [])
            if isinstance(donnees_offres, dict)
            else donnees_offres
        )

        offres_par_id = {
            str(offre.get("offer_id")): offre
            for offre in liste_offres
            if offre.get("offer_id")
        }

    except requests.exceptions.RequestException:
        offres_par_id = {}

        
    if not candidatures:
        st.info(
            "Vous n'avez pas encore de candidature enregistrée. "
            "Ajoutez votre première candidature pour commencer le suivi."
        )

    else:
        for candidature in candidatures:
            offer_id = candidature.get("offer_id")

            offre_associee = (
                offres_par_id.get(str(offer_id))
                if offer_id else None
            )

            if offre_associee:
                titre_poste = (
                    offre_associee.get("titre_poste")
                    or "Titre non disponible"
                )
            elif not offer_id:
                # Candidature ajoutée manuellement
                titre_poste = (
                    candidature.get("nom_candidat")
                    or "Candidature sans nom"
                )
            else:
                titre_poste = "Offre associée (titre indisponible)"

            with st.container(border=True):

                col1, col2 = st.columns([3, 1])

                with col1:
                    st.markdown(f"### {titre_poste}")

                    if offer_id:
                        st.caption("Candidat : " + (
                            candidature.get("nom_candidat") or "Non renseigné"
                        ))

                    st.write(
                        f"**Statut :** {candidature.get('statut', 'Non défini')}"
                    )

                    st.write(
                        f"**Date :** {candidature.get('date_candidature') or 'Non renseignée'}"
                    )

                    if candidature.get("prochaine_action"):
                        st.write(
                            f"**Prochaine action :** {candidature['prochaine_action']}"
                        )

                
                with col2:

                    candidature_id = candidature.get("candidature_id")

                    st.caption("Identifiant")
                    st.code(candidature_id[:8])

                    if st.button(
                        "🗑️ Supprimer",
                        key=f"supprimer_{candidature_id}",
                        use_container_width=True
                    ):

                        try:
                            supprimer_candidature_api(candidature_id)

                            st.session_state[
                                "message_candidature"
                            ] = "Candidature supprimée avec succès !"

                            st.rerun()

                        except requests.exceptions.RequestException as e:
                            st.error(f"Erreur de suppression : {e}")
                
                # Consulter les détails
                with st.expander("Consulter les détails"):

                    st.write("**Poste :**", titre_poste)

                    if offer_id:
                        st.write(
                            "**Candidat :**",
                            candidature.get("nom_candidat") or "Non renseigné"
                        )

                    st.write(
                        "**Statut :**",
                        candidature.get("statut") or "Non renseigné"
                    )

                    st.write(
                        "**Date de candidature :**",
                        candidature.get("date_candidature") or "Non renseignée"
                    )

                    st.write(
                        "**Date de relance :**",
                        candidature.get("date_relance") or "Non prévue"
                    )

                    st.write(
                        "**Prochaine action :**",
                        candidature.get("prochaine_action") or "Aucune"
                    )

                    st.write(
                        "**Notes :**",
                        candidature.get("notes") or "Aucune note"
                    )

                    st.write(
                        "**Identifiant de l'offre :**",
                        candidature.get("offer_id") or "Aucune offre associée"
                    )

                    st.write(
                        "**Identifiant de l'entreprise :**",
                        candidature.get("entreprise_id") or "Aucune entreprise associée"
                    )

                
                # Modifier une candidature
                with st.expander("✏️ Modifier cette candidature"):

                    candidature_id = candidature.get("candidature_id")

                    with st.form(f"form_modifier_{candidature_id}"):

                        nouveau_nom = st.text_input(
                            "Nom du poste",
                            value=titre_poste
                        )

                        statuts = [
                            "À préparer",
                            "Candidature envoyée",
                            "En attente de réponse",
                            "Entretien prévu",
                            "Acceptée",
                            "Refusée",
                            "Relance nécessaire",
                            "Archivée"
                        ]

                        statut_actuel = candidature.get("statut", "À préparer")

                        nouveau_statut = st.selectbox(
                            "Statut",
                            statuts,
                            index=(
                                statuts.index(statut_actuel)
                                if statut_actuel in statuts else 0
                            )
                        )

                        nouvelle_action = st.text_input(
                            "Prochaine action",
                            value=candidature.get("prochaine_action") or ""
                        )

                        nouvelles_notes = st.text_area(
                            "Notes",
                            value=candidature.get("notes") or ""
                        )

                        nouvelle_date_relance = st.text_input(
                            "Date de relance (AAAA-MM-JJ)",
                            value=candidature.get("date_relance") or ""
                        )

                        modifier = st.form_submit_button(
                            "Enregistrer les modifications",
                            use_container_width=True
                        )

                        if modifier:

                            data = {
                                "nom_candidat": nouveau_nom.strip() or None,
                                "statut": nouveau_statut,
                                "prochaine_action": nouvelle_action.strip() or None,
                                "notes": nouvelles_notes.strip() or None,
                                "date_relance": nouvelle_date_relance.strip() or None
                            }

                            try:
                                modifier_candidature_api(
                                    candidature_id,
                                    data
                                )

                                st.session_state[
                                    "message_candidature"
                                ] = "Candidature modifiée avec succès !"

                                st.rerun()

                            except requests.exceptions.RequestException as e:
                                st.error(
                                    f"Erreur lors de la modification : {e}"
                                )


elif page == "✨ Analyse de CV":
    st.title("✨ Analyse de CV")
    st.caption("Importez votre CV pour repérer vos compétences et identifier les offres les plus proches de votre profil.")
    fichier_cv = st.file_uploader("Votre CV (PDF, DOCX ou TXT — 5 Mo maximum)", type=["pdf", "docx", "txt"])
    utiliser_ia = st.checkbox("Enrichir le résumé et les conseils avec une IA générative (le CV sera transmis au service configuré sur le serveur).", value=False)
    if fichier_cv and st.button("Analyser mon CV", type="primary", use_container_width=True):
        try:
            with st.spinner("Lecture du CV et comparaison avec les offres…"):
                response = requests.post(
                    f"{API_URL}/api/cv/analyser",
                    headers=get_auth_headers(),
                    files={"fichier": (fichier_cv.name, fichier_cv.getvalue(), fichier_cv.type)},
                    data={"utiliser_ia": str(utiliser_ia).lower()},
                    timeout=90,
                )
            if response.ok:
                st.session_state.cv_analysis = response.json()
            else:
                try:
                    st.error(response.json().get("detail", "L’analyse a échoué."))
                except ValueError:
                    st.error("Le serveur n’a pas pu analyser ce CV.")
        except requests.exceptions.RequestException as exc:
            st.error(f"Impossible de contacter le serveur : {exc}")

    result = st.session_state.get("cv_analysis")
    if result:
        st.info(result.get("methode", "Analyse terminée."))
        st.subheader("Résumé du profil")
        st.write(result.get("resume", "Résumé indisponible."))
        st.subheader(f"Compétences repérées ({len(result.get('competences', []))})")
        if result.get("competences"):
            st.write(" · ".join(result["competences"]))
        else:
            st.warning("Aucune compétence du référentiel n’a été reconnue. Vérifiez que le CV contient du texte lisible.")
        st.subheader(f"Offres compatibles ({result.get('offres_analysees', 0)} analysées)")
        for offre in result.get("offres", []):
            with st.container(border=True):
                gauche, droite = st.columns([4, 1])
                gauche.markdown(f"**{offre['titre_poste']}** — {offre.get('entreprise', '')}")
                gauche.caption(" · ".join(x for x in [offre.get("ville"), ", ".join(offre.get("competences_communes", [])) or "Compétences à préciser"] if x))
                droite.metric("Compatibilité", f"{offre['score']} %")
                if offre.get("competences_a_developper"):
                    st.caption("À mettre en avant si vous les maîtrisez : " + ", ".join(offre["competences_a_developper"]))
                if offre.get("justification"):
                    st.caption("Analyse IA : " + offre["justification"])
                if offre.get("url_offre", "").startswith(("http://", "https://")):
                    st.link_button("Voir l’offre", offre["url_offre"])
        if result.get("conseils"):
            st.subheader("Pistes d’amélioration")
            st.caption("N’ajoutez que les compétences que vous maîtrisez réellement.")
            for conseil in result["conseils"]:
                st.write(f"• {conseil}")
        if result.get("points_forts"):
            st.subheader("Points forts")
            for point in result["points_forts"]:
                st.write(f"• {point}")

else:

    st.title(page)
    st.info("Cette fonctionnalité sera développée prochainement.")
