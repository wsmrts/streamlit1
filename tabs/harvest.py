"""Onglet 2 - Moissonneurs data.gouv.fr (fichier export-harvest*.csv).

Chaque ligne = un « moissonneur » (source de métadonnées ouvertes) avec son
type technique (backend), son organisation et son statut de validation.
"""
import json
import pandas as pd
import altair as alt
import streamlit as st

from pathlib import Path
from src.utils import show_altair, show_df

DATA = Path(__file__).resolve().parents[1] / "data" / "harvest_export.csv"


@st.cache_data
def load() -> pd.DataFrame:
    """Charge et nettoie le CSV (dates, nombre de filtres dans la config JSON)."""
    df = pd.read_csv(DATA, sep=";", encoding="utf-8-sig")  # export data.gouv : séparateur « ; »
    df["created_at"] = pd.to_datetime(df["created_at"], errors="coerce")
    df["month"] = df["created_at"].dt.to_period("M").dt.to_timestamp()
    df["organization"] = df["organization"].fillna("(non renseignée)")

    def n_filters(cfg: str) -> int:
        try:
            return len(json.loads(cfg).get("filters", []))
        except (TypeError, ValueError):
            return 0

    df["n_filters"] = df["config"].map(n_filters)
    return df


def render() -> None:
    st.header("Moissonneurs data.gouv.fr - second jeu de données")
    df = load()

    # --- KPI ------------------------------------------------------------------
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Moissonneurs", f"{len(df):,}".replace(",", "\u202f"))
    c2.metric("Organisations", df["organization"].nunique())
    c3.metric("Taux d'acceptation", f"{(df['validation'] == 'accepted').mean():.0%}")
    c4.metric("En attente", int((df["validation"] == "pending").sum()))

    left, right = st.columns(2)

    # --- Répartition par backend ---------------------------------------------
    with left:
        st.subheader("Par type technique (backend)")
        by_backend = df.groupby("backend").size().reset_index(name="n").sort_values("n", ascending=False)
        show_altair(
            alt.Chart(by_backend).mark_bar().encode(
                x=alt.X("n:Q", title="Nombre de moissonneurs"),
                y=alt.Y("backend:N", sort="-x", title=None),
                tooltip=["backend", "n"],
            ).properties(height=250)
        )

    # --- Statut de validation -------------------------------------------------
    with right:
        st.subheader("Statut de validation")
        by_val = df.groupby("validation").size().reset_index(name="n")
        show_altair(
            alt.Chart(by_val).mark_arc(innerRadius=60).encode(
                theta="n:Q",
                color=alt.Color("validation:N", legend=alt.Legend(orient="right", title=None)),
                tooltip=["validation", "n"],
            ).properties(height=250)
        )

    # --- Créations par mois ---------------------------------------------------
    st.subheader("Créations par mois")
    by_month = df.groupby(["month", "backend"]).size().reset_index(name="n")
    show_altair(
        alt.Chart(by_month).mark_bar().encode(
            x=alt.X("month:T", title="Mois"),
            y=alt.Y("n:Q", title="Nouveaux moissonneurs"),
            color=alt.Color("backend:N", legend=alt.Legend(orient="top", title=None)),
            tooltip=["month:T", "backend", "n"],
        ).properties(height=300)
    )

    # --- Top organisations + table filtrable ---------------------------------
    st.subheader("Organisations les plus actives")
    top = (df[df["organization"] != "(non renseignée)"]
           .groupby("organization").size().sort_values(ascending=False).head(10)
           .reset_index(name="n"))
    show_altair(
        alt.Chart(top).mark_bar().encode(
            x=alt.X("n:Q", title="Moissonneurs"),
            y=alt.Y("organization:N", sort="-x", title=None),
            tooltip=["organization", "n"],
        ).properties(height=320)
    )

    st.subheader("Table des données")
    choix = st.multiselect("Filtrer par validation", sorted(df["validation"].unique()),
                           default=sorted(df["validation"].unique()), key="harvest_val")
    texte = st.text_input("Rechercher un nom ou une organisation", key="harvest_q")
    vue = df[df["validation"].isin(choix)]
    if texte:
        vue = vue[(vue["name"] + " " + vue["organization"]).str.contains(
            texte, case=False, regex=False, na=False)]
    vue = vue[["name", "organization", "backend", "validation", "created_at", "url"]]
    st.caption(f"{len(vue)} résultat(s)")
    show_df(vue)
    st.download_button("Télécharger ces résultats (CSV)", vue.to_csv(index=False).encode("utf-8-sig"),
                       file_name="moissonneurs.csv", mime="text/csv")
