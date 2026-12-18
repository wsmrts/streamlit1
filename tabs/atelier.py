"""Onglet 1 - Atelier : prise en main de Streamlit avec un jeu de données simple."""
import numpy as np
import pandas as pd
import streamlit as st

from src.utils import read_csv_smart, show_altair, show_df
import altair as alt


def render() -> None:
    st.header("Atelier - premiers pas avec un jeu de données simple")
    st.write("Objectif : créer un DataFrame, l'afficher, le tracer, puis importer son propre CSV.")

    # --- 1. Un tableau simple -------------------------------------------------
    df = pd.DataFrame({"first column": [1, 2, 3, 4], "second column": [10, 20, 30, 40]})
    st.subheader("1. Un tableau")
    show_df(df)

    # --- 2. Graphique en courbes sur données aléatoires ----------------------
    st.subheader("2. Courbes (données aléatoires)")
    # seed fixe : sans elle, le graphique change à chaque interaction
    rng = np.random.default_rng(0)
    chart_data = pd.DataFrame(rng.standard_normal((20, 3)), columns=["a", "b", "c"])
    st.line_chart(chart_data)

    # --- 3. Carte -------------------------------------------------------------
    st.subheader("3. Carte (1 000 points autour de Paris-Sud)")
    map_data = pd.DataFrame(
        rng.standard_normal((1000, 2)) / [50, 50] + [48.7866632, 2.359982],
        columns=["lat", "lon"],
    )
    st.map(map_data)

    # --- 4. Widgets -----------------------------------------------------------
    st.subheader("4. Widgets")
    option = st.selectbox("Quel nombre préférez-vous ?", df["first column"], key="atelier_nombre")
    st.write("Vous avez choisi :", option)
    left, right = st.columns(2)
    if left.button("Appuyez ici", key="atelier_btn"):
        right.write("Bravo !")

    # --- 5. Import d'un CSV quelconque ---------------------------------------
    st.subheader("5. Importer un CSV")
    uploaded = st.file_uploader("Choisissez un fichier CSV", type="csv", key="atelier_upload")
    if uploaded is not None:
        try:
            csv_df = read_csv_smart(uploaded.getvalue())
        except Exception as exc:  # fichier illisible
            st.error(f"Impossible de lire ce fichier : {exc}")
            return
        st.success(f"{uploaded.name} : {len(csv_df)} lignes, {csv_df.shape[1]} colonnes")
        show_df(csv_df)
        numeriques = list(csv_df.select_dtypes("number").columns)
        if numeriques:
            y = st.selectbox("Colonne à tracer", numeriques, key="atelier_y")
            genre = st.radio("Type", ["Histogramme", "Courbe"], horizontal=True, key="atelier_type")
            base = alt.Chart(pd.DataFrame({"valeur": csv_df[y], "ligne": range(1, len(csv_df) + 1)}))
            if genre == "Courbe":
                chart = base.mark_line().encode(x="ligne:Q", y=alt.Y("valeur:Q", title=str(y)))
            else:
                chart = base.mark_bar().encode(x=alt.X("valeur:Q", bin=alt.Bin(maxbins=30), title=str(y)),
                                               y="count()")
            show_altair(chart)
            st.dataframe(csv_df[numeriques].describe())

    # --- 6. Barre de progression (remplace l'ancienne boucle bloquante) ------
    # L'ancienne version exécutait 100 x time.sleep(0.1) à chaque rechargement
    # de la page (10 s de blocage). Ici : seulement à la demande.
    if st.button("Lancer un calcul long (démo)", key="atelier_long"):
        import time
        bar = st.progress(0, text="Calcul en cours...")
        for i in range(100):
            bar.progress(i + 1, text=f"Itération {i + 1}")
            time.sleep(0.02)
        st.success("... et voilà, c'est terminé !")

    with st.expander("FAQ"):
        st.write("Ici, on peut mettre des explications longues sur le contexte et le type de figure.")
