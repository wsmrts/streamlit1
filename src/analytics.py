"""Calculs data marketing (sans Streamlit)."""
import math
import numpy as np
import pandas as pd


def anomalies(daily: pd.Series, seuil: float, fenetre: int = 28) -> pd.DataFrame:
    """Score z robuste : écart à la médiane des `fenetre` jours précédents (MAD)."""
    past = daily.shift(1).rolling(fenetre, min_periods=14)
    med = past.median()
    mad = past.apply(lambda x: np.median(np.abs(x - np.median(x))), raw=True)
    z = (daily - med) / (1.4826 * mad.replace(0, np.nan))
    return pd.DataFrame({"valeur": daily, "médiane": med, "z": z, "anomalie": z.abs() > seuil})


def optimize_budget(spend: pd.Series, revenue: pd.Series, total: float,
                    elasticite: float, variation: float) -> pd.Series:
    """Répartit `total` en maximisant le CA sous CA = CA0 * (budget/budget0) ** elasticite.

    Chaque canal reste dans [1 - variation, 1 + variation] x son budget actuel.
    Résolution : bissection sur le revenu marginal commun à tous les canaux.
    """
    roas = revenue / spend
    lo, hi = -6.0, 6.0  # log10 du revenu marginal
    for _ in range(100):
        mid = (lo + hi) / 2
        x = spend * (elasticite * roas / 10 ** mid) ** (1 / (1 - elasticite))
        x = x.clip(spend * (1 - variation), spend * (1 + variation))
        lo, hi = (mid, hi) if x.sum() > total else (lo, mid)
    return x


def ab_test(n_a: int, c_a: int, n_b: int, c_b: int) -> tuple[float, float, float]:
    """Test z bilatéral de deux proportions : (taux A, taux B, p-value)."""
    p_a, p_b = c_a / n_a, c_b / n_b
    p = (c_a + c_b) / (n_a + n_b)
    se = math.sqrt(p * (1 - p) * (1 / n_a + 1 / n_b))
    z = (p_b - p_a) / se if se else 0.0
    return p_a, p_b, math.erfc(abs(z) / math.sqrt(2))
