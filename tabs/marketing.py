"""Onglet 3 - Dashboard Marketing : performance des campagnes (janv. - oct. 2026).

Données : data/marketing_campaigns.csv (générées par src/generate_marketing_data.py).
Indicateurs : dépenses, CA, ROAS, CTR, CPC, CPL, CPA, taux de conversion.
"""
import time
from pathlib import Path
import altair as alt
import pandas as pd
import streamlit as st

from src.utils import eur, num, pct, show_altair, show_df

DATA = Path(__file__).resolve().parents[1] / "data" / "marketing_campaigns.csv"


# ------------------------------------------------------------------ données
@st.cache_data
def load() -> pd.DataFrame:
    df = pd.read_csv(DATA, parse_dates=["date"])
    df["month"] = df["date"].dt.to_period("M").dt.to_timestamp()
    return df


def kpis(d: pd.DataFrame) -> dict:
    """Calcule les indicateurs à partir de sommes (et non de moyennes de ratios)."""
    s = d[["spend", "impressions", "clicks", "leads", "conversions", "revenue"]].sum()
    div = lambda a, b: a / b if b else 0.0  # division sûre
    return {
        "spend": s.spend, "revenue": s.revenue, "conversions": s.conversions, "leads": s.leads,
        "roas": div(s.revenue, s.spend),
        "ctr": div(s.clicks, s.impressions),
        "cpc": div(s.spend, s.clicks),
        "cpl": div(s.spend, s.leads),
        "cpa": div(s.spend, s.conversions),
        "cvr": div(s.conversions, s.clicks),
    }


def with_ratios(g: pd.DataFrame) -> pd.DataFrame:
    """Ajoute les ratios à un tableau agrégé (par canal, campagne, mois...)."""
    g = g.copy()
    g["ROAS"] = g["revenue"] / g["spend"].replace(0, pd.NA)
    g["CTR"] = g["clicks"] / g["impressions"].replace(0, pd.NA)
    g["CPA"] = g["spend"] / g["conversions"].replace(0, pd.NA)
    g["Conv."] = g["conversions"] / g["clicks"].replace(0, pd.NA)
    return g


SUM_COLS = ["spend", "impressions", "clicks", "leads", "conversions", "revenue"]


# ------------------------------------------------------------------ rendu
def render() -> None:
    st.header("Dashboard Marketing - performance des campagnes")
    st.caption("Jeu de données synthétique (18 240 lignes) : 12 campagnes x 5 régions x 304 jours.")
    df = load()

    # ---- Filtres (dans l'onglet, pas dans la sidebar globale) ---------------
    f1, f2, f3 = st.columns([2, 2, 2])
    dmin, dmax = df["date"].min().date(), df["date"].max().date()
    periode = f1.date_input("Période", (dmin, dmax), min_value=dmin, max_value=dmax, key="mk_periode")
    canaux = f2.multiselect("Canaux", sorted(df["channel"].unique()),
                            default=sorted(df["channel"].unique()), key="mk_canaux")
    regions = f3.multiselect("Régions", sorted(df["region"].unique()),
                             default=sorted(df["region"].unique()), key="mk_regions")

    # date_input renvoie 1 date tant que l'utilisateur n'a pas choisi la fin
    if not isinstance(periode, (tuple, list)) or len(periode) != 2:
        st.info("Sélectionnez une date de début et une date de fin.")
        return
    start, end = pd.Timestamp(periode[0]), pd.Timestamp(periode[1])

    mask = df["channel"].isin(canaux) & df["region"].isin(regions)
    cur = df[mask & df["date"].between(start, end)]
    if cur.empty:
        st.warning("Aucune donnée pour cette sélection.")
        return

    # Période précédente de même durée -> variations des KPI
    span = end - start + pd.Timedelta(days=1)
    prev = df[mask & df["date"].between(start - span, start - pd.Timedelta(days=1))]
    k, kp = kpis(cur), (kpis(prev) if not prev.empty else None)

    def delta(key: str, inverse: bool = False):
        """Variation relative vs période précédente (None si indisponible)."""
        if not kp or not kp[key]:
            return None, "normal"
        v = k[key] / kp[key] - 1
        return f"{v:+.1%}".replace(".", ","), ("inverse" if inverse else "normal")

    # ---- KPI -----------------------------------------------------------------
    row1 = st.columns(4)
    row2 = st.columns(4)
    row1[0].metric("Dépenses", eur(k["spend"]), delta("spend")[0], delta_color="off")
    row1[1].metric("Chiffre d'affaires", eur(k["revenue"]), delta("revenue")[0])
    row1[2].metric("ROAS", f"{k['roas']:.2f}".replace(".", ","), delta("roas")[0])
    row1[3].metric("Conversions", num(k["conversions"]), delta("conversions")[0])
    row2[0].metric("CTR", pct(k["ctr"], 2), delta("ctr")[0])
    row2[1].metric("CPC", f"{k['cpc']:.2f} €".replace(".", ","), delta("cpc", True)[0], delta_color="inverse")
    row2[2].metric("CPA", f"{k['cpa']:.2f} €".replace(".", ","), delta("cpa", True)[0], delta_color="inverse")
    row2[3].metric("Taux de conversion", pct(k["cvr"], 2), delta("cvr")[0])
    st.caption("Variations calculées par rapport à la période précédente de même durée.")

    t1, t2, t3 = st.tabs(["Vue d'ensemble", "Canaux & campagnes", "Données"])

    # ===================== Vue d'ensemble =====================================
    with t1:
        # Évolution hebdomadaire dépenses vs CA
        st.subheader("Dépenses vs chiffre d'affaires (hebdomadaire)")
        weekly = (cur.set_index("date")[["spend", "revenue"]].resample("W").sum().reset_index()
                  .melt("date", var_name="Indicateur", value_name="€"))
        weekly["Indicateur"] = weekly["Indicateur"].map({"spend": "Dépenses", "revenue": "Chiffre d'affaires"})
        show_altair(
            alt.Chart(weekly).mark_line(strokeWidth=2.5, point=True).encode(
                x=alt.X("date:T", title="Semaine"),
                y=alt.Y("€:Q", title="Euros"),
                color=alt.Color("Indicateur:N", legend=alt.Legend(orient="top", title=None)),
                tooltip=[alt.Tooltip("date:T", title="Semaine"), "Indicateur:N",
                         alt.Tooltip("€:Q", format=",.0f")],
            ).properties(height=330).interactive()
        )

        # Animation : les semaines apparaissent une à une (axes fixes)
        if st.button("▶️ Rejouer l'évolution", key="mk_replay"):
            slot = st.empty()
            x_dom = [weekly["date"].min().isoformat(), weekly["date"].max().isoformat()]
            y_dom = [0, float(weekly["€"].max()) * 1.05]
            for semaine in sorted(weekly["date"].unique()):
                with slot:
                    show_altair(alt.Chart(weekly[weekly["date"] <= semaine]).mark_line(point=True).encode(
                        x=alt.X("date:T", title="Semaine", scale=alt.Scale(domain=x_dom)),
                        y=alt.Y("€:Q", title="Euros", scale=alt.Scale(domain=y_dom)),
                        color=alt.Color("Indicateur:N", legend=alt.Legend(orient="top", title=None)),
                    ).properties(height=300))
                time.sleep(0.08)

        c_left, c_right = st.columns(2)

        # Répartition du CA par canal (donut)
        with c_left:
            st.subheader("Part du CA par canal")
            share = cur.groupby("channel")["revenue"].sum().reset_index()
            share["Part"] = share["revenue"] / share["revenue"].sum()
            show_altair(
                alt.Chart(share).mark_arc(innerRadius=60).encode(
                    theta="revenue:Q",
                    color=alt.Color("channel:N", legend=alt.Legend(orient="right", title=None)),
                    tooltip=["channel:N", alt.Tooltip("revenue:Q", format=",.0f", title="CA €"),
                             alt.Tooltip("Part:Q", format=".1%")],
                ).properties(height=300)
            )

        # Funnel : impressions -> clics -> leads -> conversions
        with c_right:
            st.subheader("Entonnoir de conversion")
            tot = cur[["impressions", "clicks", "leads", "conversions"]].sum()
            funnel = pd.DataFrame({
                "Étape": ["Impressions", "Clics", "Leads", "Conversions"],
                "Volume": tot.values,
            })
            funnel["Taux vs étape précédente"] = (funnel["Volume"] / funnel["Volume"].shift(1)).fillna(1)
            order = list(funnel["Étape"])
            bars = alt.Chart(funnel).mark_bar().encode(
                y=alt.Y("Étape:N", sort=order, title=None),
                x=alt.X("Volume:Q", scale=alt.Scale(type="symlog"), title="Volume (échelle logarithmique)"),
                tooltip=["Étape", alt.Tooltip("Volume:Q", format=",.0f"),
                         alt.Tooltip("Taux vs étape précédente:Q", format=".2%")],
            )
            txt = bars.mark_text(align="left", dx=4).encode(text=alt.Text("Volume:Q", format=",.0f"))
            show_altair((bars + txt).properties(height=300))

        # Saisonnalité : jour de semaine x mois (heatmap du CA)
        st.subheader("Saisonnalité : CA par mois et jour de semaine")
        heat = cur.assign(jour=cur["date"].dt.dayofweek, mois=cur["date"].dt.to_period("M").astype(str)) \
                  .groupby(["mois", "jour"])["revenue"].sum().reset_index()
        jours = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]
        heat["Jour"] = heat["jour"].map(dict(enumerate(jours)))
        show_altair(
            alt.Chart(heat).mark_rect().encode(
                x=alt.X("mois:O", title="Mois"),
                y=alt.Y("Jour:O", sort=jours, title=None),
                color=alt.Color("revenue:Q", title="CA €", scale=alt.Scale(scheme="blues")),
                tooltip=["mois", "Jour", alt.Tooltip("revenue:Q", format=",.0f", title="CA €")],
            ).properties(height=240)
        )

    # ===================== Canaux & campagnes =================================
    with t2:
        by_channel = with_ratios(cur.groupby("channel")[SUM_COLS].sum().reset_index())

        st.subheader("ROAS par canal")
        st.caption("ROAS = chiffre d'affaires / dépenses. La ligne rouge marque le seuil de 1 (rentabilité brute).")
        bars = alt.Chart(by_channel).mark_bar().encode(
            x=alt.X("ROAS:Q", title="ROAS"),
            y=alt.Y("channel:N", sort="-x", title=None),
            color=alt.Color("ROAS:Q", legend=None, scale=alt.Scale(scheme="tealblues")),
            tooltip=["channel", alt.Tooltip("ROAS:Q", format=".2f"),
                     alt.Tooltip("spend:Q", format=",.0f", title="Dépenses €"),
                     alt.Tooltip("revenue:Q", format=",.0f", title="CA €")],
        )
        rule = alt.Chart(pd.DataFrame({"x": [1]})).mark_rule(color="red", strokeDash=[5, 4]).encode(x="x:Q")
        show_altair((bars + rule).properties(height=300))

        st.subheader("Dépenses vs CA par canal (taille = conversions)")
        show_altair(
            alt.Chart(by_channel).mark_circle(opacity=0.8).encode(
                x=alt.X("spend:Q", title="Dépenses €"),
                y=alt.Y("revenue:Q", title="CA €"),
                size=alt.Size("conversions:Q", legend=None, scale=alt.Scale(range=[200, 2500])),
                color=alt.Color("channel:N", legend=alt.Legend(orient="right", title=None)),
                tooltip=["channel", alt.Tooltip("ROAS:Q", format=".2f"),
                         alt.Tooltip("CPA:Q", format=".2f")],
            ).properties(height=340).interactive()
        )

        st.subheader("Classement des campagnes")
        by_camp = with_ratios(cur.groupby(["channel", "campaign"])[SUM_COLS].sum().reset_index())
        by_camp = by_camp.sort_values("ROAS", ascending=False)
        table = by_camp.rename(columns={
            "channel": "Canal", "campaign": "Campagne", "spend": "Dépenses €", "revenue": "CA €",
            "impressions": "Impressions", "clicks": "Clics", "leads": "Leads", "conversions": "Conversions"})
        show_df(
            table[["Canal", "Campagne", "Dépenses €", "CA €", "ROAS", "CTR", "CPA", "Conv.", "Conversions"]],
            hide_index=True,
            column_config={
                "Dépenses €": st.column_config.NumberColumn(format="%.0f"),
                "CA €": st.column_config.NumberColumn(format="%.0f"),
                "ROAS": st.column_config.ProgressColumn(format="%.2f", min_value=0,
                                                       max_value=float(max(table["ROAS"].max(), 1))),
                "CTR": st.column_config.NumberColumn(format="percent"),
                "Conv.": st.column_config.NumberColumn(format="percent"),
                "CPA": st.column_config.NumberColumn(format="%.2f €"),
            },
        )

        # Lecture automatique : meilleure / pire campagne (insight pour le commentaire oral)
        best, worst = by_camp.iloc[0], by_camp.iloc[-1]
        st.info(f"**À retenir** - meilleure campagne : **{best['campaign']}** ({best['channel']}, ROAS "
                f"{float(best['ROAS']):.2f}) ; moins performante : **{worst['campaign']}** "
                f"({worst['channel']}, ROAS {float(worst['ROAS']):.2f}).")

        st.subheader("Suivi d'objectif")
        cible = st.number_input("ROAS minimum visé", 0.0, value=3.0, step=0.5, key="mk_cible")
        sous = by_camp[by_camp["ROAS"] < cible]
        st.progress(1 - len(sous) / len(by_camp),
                    text=f"{len(by_camp) - len(sous)} campagne(s) sur {len(by_camp)} atteignent l'objectif")
        for _, r in sous.iterrows():
            st.warning(f"{r['campaign']} ({r['channel']}) : ROAS {float(r['ROAS']):.2f}")

    # ===================== Données ============================================
    with t3:
        st.subheader("Évolution mensuelle")
        monthly = with_ratios(cur.groupby("month")[SUM_COLS].sum().reset_index())
        show_df(monthly.assign(month=monthly["month"].dt.strftime("%Y-%m")), hide_index=True)
        st.subheader("Données détaillées filtrées")
        show_df(cur.drop(columns="month"), hide_index=True)
        st.download_button("Télécharger la sélection (CSV)",
                           cur.drop(columns="month").to_csv(index=False).encode("utf-8"),
                           file_name="marketing_selection.csv", mime="text/csv")
