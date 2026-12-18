"""Animations : apparition des KPI et des onglets, texte progressif."""
import re
import time
import streamlit as st

CSS = """<style>
@keyframes monte { from {opacity: 0; transform: translateY(14px);} to {opacity: 1; transform: none;} }
@keyframes fondu { from {opacity: 0;} to {opacity: 1;} }
[data-testid="stMetric"] { animation: monte .6s ease-out both; transition: transform .2s; }
[data-testid="stMetric"]:hover { transform: translateY(-4px); }
[role="tabpanel"] { animation: fondu .5s ease-in; }
@media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } }
</style>"""


def mots(texte: str, delai: float = 0.015):
    """Restitue un texte mot par mot, pour st.write_stream."""
    for morceau in re.split(r"(?<=\s)", texte):
        yield morceau
        time.sleep(delai)
