"""Onglet IA & LLM : assistant, annonces, anomalies, budget, test A/B."""
import json
import altair as alt
import pandas as pd
import streamlit as st

from src.anim import mots
from src.analytics import ab_test, anomalies, optimize_budget
from src.llm import MODELS, ask, unverified_numbers
from src.utils import eur, pct, show_altair, show_df
from tabs.marketing import SUM_COLS, load, with_ratios


def _context(df: pd.DataFrame) -> str:
    """Agrégats envoyés au LLM (jamais les lignes brutes)."""
    blocs = [f"Période : {df['date'].min():%d/%m/%Y} au {df['date'].max():%d/%m/%Y}"]
    for cols in (["channel"], ["channel", "campaign"], ["month"]):
        g = with_ratios(df.groupby(cols)[SUM_COLS].sum().reset_index())
        g["CTR"] *= 100
        g["Conv."] *= 100
        g = g.rename(columns={"CTR": "CTR_%", "Conv.": "Conv_%"})
        blocs.append(g.to_csv(index=False, float_format="%.2f", date_format="%Y-%m"))
    return "\n".join(blocs)


def _assistant(df: pd.DataFrame, model: str) -> None:
    question = st.text_area(
        "Votre question sur les données",
        "Fais 3 constats et 3 recommandations d'actions, avec un test à mener pour chacune.",
        key="ia_question")
    if st.button("Analyser", key="ia_go"):
        ctx = _context(df)
        answer = ask(f"<donnees>\n{ctx}\n</donnees>\n\nQuestion : {question}", model)
        if answer:
            st.session_state["ia_answer"] = (answer, ctx)
            st.session_state["ia_fresh"] = True
    if "ia_answer" in st.session_state:
        answer, ctx = st.session_state["ia_answer"]
        if st.session_state.pop("ia_fresh", False):
            st.write_stream(mots(answer))
        else:
            st.markdown(answer)
        st.caption("Dernière analyse générée : relancez-la si vous changez les filtres.")
        missing = unverified_numbers(answer, ctx)
        if missing:
            st.warning("Garde-fou : chiffres absents des données, à vérifier : " + ", ".join(missing))
        else:
            st.success("Garde-fou : chaque chiffre contrôlé figure dans les données (le sens reste à relire).")
        st.download_button("Télécharger l'analyse", answer, file_name="analyse_ia.md", key="ia_dl")


def _annonces(model: str) -> None:
    c1, c2 = st.columns(2)
    produit = c1.text_input("Produit / offre", "Formation en ligne Data Marketing", key="ad_produit")
    cible = c2.text_input("Cible", "Étudiants et jeunes actifs", key="ad_cible")
    ton = c1.selectbox("Ton", ["Informatif", "Enthousiaste", "Premium", "Urgence"], key="ad_ton")
    n = c2.slider("Variantes", 2, 6, 3, key="ad_n")
    if not st.button("Générer des annonces", key="ad_go"):
        return
    prompt = (f"Rédige {n} annonces Google Ads pour : {produit}. Cible : {cible}. Ton : {ton}. "
              "Titre de 30 caractères maximum, description de 90 maximum, angle différent pour chacune. "
              "N'invente ni prix ni promesse. Réponds uniquement par un tableau JSON "
              'de la forme [{"angle": "", "titre": "", "description": ""}].')
    answer = ask(prompt, model, system="Tu es concepteur-rédacteur publicitaire francophone.")
    if not answer:
        return
    try:
        ads = pd.DataFrame(json.loads(answer[answer.index("["):answer.rindex("]") + 1]))
        ads["car. titre"] = ads["titre"].str.len()
        ads["car. desc."] = ads["description"].str.len()
        ads["conforme"] = (ads["car. titre"] <= 30) & (ads["car. desc."] <= 90)
    except (ValueError, KeyError):
        st.warning("Réponse non structurée, affichée telle quelle.")
        st.write(answer)
        return
    show_df(ads, hide_index=True)


def _anomalies(df: pd.DataFrame) -> None:
    c1, c2, c3 = st.columns(3)
    canal = c1.selectbox("Canal", sorted(df["channel"].unique()), key="an_canal")
    metric = c2.selectbox("Indicateur", ["CPA", "ROAS", "Dépenses"], key="an_metric")
    seuil = c3.slider("Sensibilité (seuil z)", 2.0, 6.0, 3.5, 0.5, key="an_seuil")
    d = df[df["channel"] == canal].groupby("date")[["spend", "revenue", "conversions"]].sum()
    if st.checkbox("Simuler un incident (dépenses x3 sur un jour, pour la démo)", key="an_demo"):
        d.loc[d.index[len(d) * 3 // 4], "spend"] *= 3
    serie = {"CPA": d["spend"] / d["conversions"].where(d["conversions"] > 0),
             "ROAS": d["revenue"] / d["spend"], "Dépenses": d["spend"]}[metric]
    res = anomalies(serie, seuil).reset_index()
    base = alt.Chart(res).encode(x=alt.X("date:T", title=None))
    show_altair(
        base.mark_line().encode(y=alt.Y("valeur:Q", title=metric))
        + base.mark_line(strokeDash=[4, 4], color="gray").encode(y="médiane:Q")
        + base.transform_filter("datum.anomalie").mark_point(color="red", size=90, filled=True)
        .encode(y="valeur:Q", tooltip=["date:T", "valeur:Q", "z:Q"]))
    st.caption(f"{int(res['anomalie'].sum())} jour(s) atypique(s). Il faut au moins 15 jours d'historique. "
               "Les week-ends peuvent ressortir sur les dépenses.")


def _budget(df: pd.DataFrame) -> None:
    st.caption("Simulation : le modèle de saturation est une hypothèse, non estimée sur les données.")
    c1, c2, c3 = st.columns(3)
    variation = c1.slider("Variation max par canal", 10, 50, 30, 5, format="%d %%", key="bu_var") / 100
    delta = c2.slider("Budget total", -10, 10, 0, format="%d %%", key="bu_total") / 100
    elast = c3.slider("Élasticité (1 = pas de saturation)", 0.3, 0.9, 0.6, 0.05, key="bu_elast")
    g = df.groupby("channel")[["spend", "revenue"]].sum()
    new = optimize_budget(g["spend"], g["revenue"], g["spend"].sum() * (1 + delta), elast, variation)
    ca = g["revenue"] * (new / g["spend"]) ** elast
    m1, m2 = st.columns(2)
    m1.metric("Budget simulé", eur(new.sum()), pct(new.sum() / g["spend"].sum() - 1), delta_color="off")
    m2.metric("CA estimé", eur(ca.sum()), pct(ca.sum() / g["revenue"].sum() - 1))
    show_df(pd.DataFrame({"Budget actuel €": g["spend"].round(), "Budget proposé €": new.round(),
                          "Écart %": ((new / g["spend"] - 1) * 100).round(1), "CA estimé €": ca.round()}))


def _ab() -> None:
    a, b = st.columns(2)
    n_a = a.number_input("Visiteurs A", 1, value=5000, key="ab_na")
    c_a = a.number_input("Conversions A", 0, value=200, key="ab_ca")
    n_b = b.number_input("Visiteurs B", 1, value=5000, key="ab_nb")
    c_b = b.number_input("Conversions B", 0, value=250, key="ab_cb")
    if c_a > n_a or c_b > n_b:
        st.error("Les conversions ne peuvent pas dépasser les visiteurs.")
        return
    p_a, p_b, p = ab_test(n_a, c_a, n_b, c_b)
    st.write(f"Taux A : **{pct(p_a, 2)}** · Taux B : **{pct(p_b, 2)}** · p-value : **{p:.4f}**")
    if p < 0.05:
        st.success(f"Différence significative au seuil de 5 % : {'B' if p_b > p_a else 'A'} fait mieux.")
        if st.button("🎉 Annoncer le gagnant", key="ab_fete"):
            st.balloons()
    else:
        st.info("Pas de différence significative au seuil de 5 %.")


def render() -> None:
    st.header("IA & LLM appliqués au marketing")
    df = load()
    with st.expander("Réglages du LLM"):
        st.text_input("Clé API Anthropic (non enregistrée)", type="password", key="llm_key")
        model = st.selectbox("Modèle", MODELS, key="llm_model")
    canaux = sorted(df["channel"].unique())
    choix = st.multiselect("Canaux analysés", canaux, default=canaux, key="ia_canaux")
    df = df[df["channel"].isin(choix)]
    if df.empty:
        st.warning("Sélectionnez au moins un canal.")
        return
    t1, t2, t3, t4, t5 = st.tabs(["💬 Assistant", "✍️ Annonces", "🚨 Anomalies", "💶 Budget", "⚖️ Test A/B"])
    with t1:
        _assistant(df, model)
    with t2:
        _annonces(model)
    with t3:
        _anomalies(df)
    with t4:
        _budget(df)
    with t5:
        _ab()
