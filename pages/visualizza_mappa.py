import base64
import plotly.graph_objects as go
import requests
import streamlit as st

st.set_page_config(layout="wide")

# --- 0. CONTROLLO ACCESSO PROPRIETARIO ---
is_proprietario = st.session_state.get("ruolo_corrente") == "Proprietario"

if not is_proprietario:
    st.error("🚨 Accesso Negato: questa sezione è riservata esclusivamente al proprietario.")
    st.info("Torna alla pagina principale del Diario Alimentare ed effettua il login con le credenziali da amministratore.")
    st.stop()

# --- STYLING CSS RESPONSIVE (PC, TABLET, SMARTPHONE) ---
st.markdown(
    """
    <style>
        /* --- DESKTOP (> 1024px) --- */
        .block-container {
            padding-top: 2rem;
            padding-bottom: 2rem;
            padding-left: 2.5rem;
            padding-right: 2.5rem;
            max-width: 100% !important;
        }
        div[data-testid="stMetricValue"] {
            font-size: 1.5rem !important;
        }

        /* --- TABLET (769px - 1024px) --- */
        @media (max-width: 1024px) and (min-width: 769px) {
            .block-container {
                padding-top: 1.5rem !important;
                padding-left: 1.25rem !important;
                padding-right: 1.25rem !important;
            }
            h1 {
                font-size: 1.9rem !important;
            }
            h2, h3, .stSubheader {
                font-size: 1.25rem !important;
            }
            div[data-testid="stMetricValue"] {
                font-size: 1.25rem !important;
            }
            [data-testid="stHorizontalBlock"] {
                flex-wrap: wrap !important;
                gap: 0.75rem !important;
            }
            [data-testid="stHorizontalBlock"] > [data-testid="column"] {
                flex: 1 1 46% !important;
                min-width: 46% !important;
            }
        }

        /* --- SMARTPHONE (<= 768px) --- */
        @media (max-width: 768px) {
            .block-container {
                padding-top: 1rem !important;
                padding-bottom: 1.5rem !important;
                padding-left: 0.75rem !important;
                padding-right: 0.75rem !important;
            }
            h1 {
                font-size: 1.55rem !important;
                line-height: 1.25 !important;
            }
            h2, h3, .stSubheader {
                font-size: 1.2rem !important;
            }
            div[data-testid="stMetricValue"] {
                font-size: 1.15rem !important;
            }
            [data-testid="stHorizontalBlock"] {
                flex-wrap: wrap !important;
                gap: 0.5rem !important;
            }
            [data-testid="stHorizontalBlock"] > [data-testid="column"] {
                flex: 1 1 100% !important;
                min-width: 100% !important;
            }
            .stButton > button, .stDownloadButton > button {
                width: 100% !important;
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)

map_url = st.session_state.get("map_url_to_view") or st.session_state.get("selected_activity_id")
activity_title = st.session_state.get("activity_title_to_view") or st.session_state.get(
    "selected_activity_title", "Dettaglio Tracciato"
)
activity_date = st.session_state.get("activity_date_to_view") or st.session_state.get("selected_activity_date", "")

titolo_completo = f"{activity_title} ({activity_date})" if activity_date else activity_title
st.title(f"🗺️ {titolo_completo}")

if not map_url:
    st.warning("Nessun tracciato selezionato. Torna alla pagina Uscite e seleziona un'attività.")
    if st.button("⬅️ Torna alla Gestione Uscite", use_container_width=True):
        st.switch_page("pages/uscite.py")
    st.stop()

try:
    API_KEY = st.secrets["intervals"]["api_key"]
except Exception:
    st.error("Configura la chiave API nei secrets.")
    st.stop()

auth_credentials = ("API_KEY", API_KEY.strip())

activity_id = str(map_url).strip()
clean_id = "".join(c for c in activity_id if c.isdigit())
if not clean_id:
    clean_id = activity_id

target_url = f"https://intervals.icu/api/v1/activity/{clean_id}/streams"

try:
    response = requests.get(target_url, auth=auth_credentials)
    if response.status_code == 404 and activity_id != clean_id:
        target_url = f"https://intervals.icu/api/v1/activity/{activity_id}/streams"
        response = requests.get(target_url, auth=auth_credentials)

    if response.status_code == 200:
        data = response.json()

        lats = []
        lons = []
        distance_meters = 0
        moving_time = 0
        total_elevation_gain = 0

        if isinstance(data, list):
            for stream in data:
                if isinstance(stream, dict):
                    stype = stream.get("type")
                    if stype in ["latlng", "lating"]:
                        lat_data = stream.get("data", [])
                        lon_data = stream.get("data2", [])

                        if (
                            isinstance(lat_data, list)
                            and isinstance(lon_data, list)
                            and len(lat_data) == len(lon_data)
                            and len(lat_data) > 0
                        ):
                            for lat, lon in zip(lat_data, lon_data):
                                if lat is not None and lon is not None:
                                    lats.append(float(lat))
                                    lons.append(float(lon))
                        elif isinstance(lat_data, list) and len(lat_data) > 0:
                            for pt in lat_data:
                                if isinstance(pt, (list, tuple)) and len(pt) >= 2:
                                    if pt[0] is not None and pt[1] is not None:
                                        lats.append(float(pt[0]))
                                        lons.append(float(pt
