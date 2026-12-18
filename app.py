"""
Point d'entrée de l'application Streamlit.

Lancer :   streamlit run app.py
Organisation :
    app.py                      -> mise en page + onglets (ce fichier)
    tabs/atelier.py             -> onglet 1 : jeu de données simple (prise en main)
    tabs/harvest.py             -> onglet 2 : export data.gouv.fr (CSV fourni)
    tabs/marketing.py           -> onglet 3 : dashboard marketing
    tabs/cv.py + cv_data.py     -> onglet 4 : CV / portfolio
    src/                        -> utilitaires + génération des données marketing
    data/                       -> fichiers CSV
"""
from pathlib import Path
import streamlit as st

from src.anim import CSS
from tabs import atelier, cv, harvest, ia, marketing

ROOT = Path(__file__).resolve().parent

st.set_page_config(page_title="Dashboard Marketing - Wassim SARRAD MOHAMED", page_icon="📊", layout="wide")

# Génère le CSV marketing s'il est absent (premier lancement)
if not (ROOT / "data" / "marketing_campaigns.csv").exists():
    from src.generate_marketing_data import generate
    generate().to_csv(ROOT / "data" / "marketing_campaigns.csv", index=False)

st.markdown(CSS, unsafe_allow_html=True)
st.title("Dashboard Open Data & Marketing - Oct. 2026")

tab_marketing, tab_ia, tab_harvest, tab_atelier, tab_cv = st.tabs(
    ["📈 Marketing", "🤖 IA & LLM", "🗂️ Open Data (harvest)", "🧪 Atelier", "👤 CV / Portfolio"]
)
with tab_marketing:
    marketing.render()
with tab_ia:
    ia.render()
with tab_harvest:
    harvest.render()
with tab_atelier:
    atelier.render()
with tab_cv:
    cv.render()
