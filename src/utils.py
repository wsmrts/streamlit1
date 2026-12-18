"""Fonctions utilitaires partagées par tous les onglets."""
import io
import altair as alt
import pandas as pd
import streamlit as st


def show_altair(chart: alt.Chart) -> None:
    """Affiche un graphique Altair (compatible anciennes et nouvelles versions de Streamlit)."""
    try:
        st.altair_chart(chart, width="stretch")
    except TypeError:
        st.altair_chart(chart, use_container_width=True)


def show_df(df: pd.DataFrame, **kwargs) -> None:
    """Affiche un DataFrame pleine largeur (même compatibilité)."""
    try:
        st.dataframe(df, width="stretch", **kwargs)
    except TypeError:
        st.dataframe(df, use_container_width=True, **kwargs)


def read_csv_smart(raw: bytes) -> pd.DataFrame:
    """Lit un CSV en devinant l'encodage et le séparateur (, ; tabulation |)."""
    last_error = None
    for encoding in ("utf-8-sig", "latin-1"):
        try:
            return pd.read_csv(io.BytesIO(raw), sep=None, engine="python", encoding=encoding)
        except UnicodeDecodeError as exc:
            last_error = exc
    raise last_error  # type: ignore[misc]


def eur(x: float) -> str:
    """Format monétaire français : 12 345 €."""
    return f"{x:,.0f} €".replace(",", "\u202f")


def pct(x: float, digits: int = 1) -> str:
    """Format pourcentage : 3,4 %."""
    return f"{x:.{digits}%}".replace(".", ",")


def num(x: float) -> str:
    """Nombre avec espaces fines : 1 234 567."""
    return f"{x:,.0f}".replace(",", "\u202f")
