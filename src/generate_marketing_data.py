"""
Génère un jeu de données marketing synthétique (reproductible) :
    data/marketing_campaigns.csv

Une ligne = 1 jour x 1 campagne x 1 région.
Lancer :  python src/generate_marketing_data.py
Le générateur est « seedé » : mêmes données à chaque exécution.
"""
from pathlib import Path
import numpy as np
import pandas as pd

RNG = np.random.default_rng(42)  # graine fixe -> résultats identiques

# (canal, campagne, budget/jour de base €, CPC €, CTR, taux lead, taux conv. des leads, panier moyen €)
CAMPAIGNS = [
    ("Google Ads", "Search - Marque",        120, 0.45, 0.080, 0.12, 0.30, 85),
    ("Google Ads", "Search - Générique",     210, 1.10, 0.030, 0.07, 0.20, 90),
    ("Google Ads", "Shopping",               160, 0.60, 0.022, 0.05, 0.35, 70),
    ("Meta Ads",   "Prospection Facebook",   150, 0.70, 0.012, 0.04, 0.15, 65),
    ("Meta Ads",   "Retargeting Instagram",   90, 0.50, 0.020, 0.08, 0.28, 75),
    ("LinkedIn",   "Lead Gen B2B",           140, 4.20, 0.007, 0.10, 0.10, 320),
    ("TikTok",     "Spark Ads Jeunes",       100, 0.30, 0.009, 0.03, 0.10, 45),
    ("Email",      "Newsletter hebdo",         8, 0.05, 0.035, 0.09, 0.22, 60),
    ("Email",      "Panier abandonné",         6, 0.04, 0.060, 0.15, 0.30, 68),
    ("SEO",        "Blog & contenus",         25, 0.10, 0.025, 0.06, 0.18, 72),
    ("Affiliation","Programme partenaires",   70, 0.55, 0.015, 0.05, 0.25, 80),
    ("Display",    "Bannières programmatiques", 80, 0.35, 0.004, 0.02, 0.12, 55),
]
REGIONS = {"Île-de-France": 0.34, "Auvergne-Rhône-Alpes": 0.20,
           "Occitanie": 0.14, "Nouvelle-Aquitaine": 0.16, "Hauts-de-France": 0.16}


def seasonality(dates: pd.DatetimeIndex) -> np.ndarray:
    """Coefficient saisonnier : creux d'été, pic de rentrée, baisse le week-end."""
    doy = dates.dayofyear.to_numpy()
    base = 1 + 0.15 * np.sin((doy - 60) / 365 * 2 * np.pi)          # vague annuelle
    base = base * np.where(dates.month == 8, 0.75, 1.0)             # août calme
    base = base * np.where(dates.month == 9, 1.20, 1.0)             # rentrée
    base = base * np.where(dates.dayofweek >= 5, 0.80, 1.0)         # week-end
    return base


def generate() -> pd.DataFrame:
    dates = pd.date_range("2026-01-01", "2026-10-31", freq="D")
    season = seasonality(dates)
    rows = []
    for channel, camp, budget, cpc, ctr, lead_r, conv_r, aov in CAMPAIGNS:
        # tendance : certaines campagnes s'améliorent / se dégradent au fil du temps
        drift = np.linspace(1, RNG.uniform(0.85, 1.25), len(dates))
        for region, share in REGIONS.items():
            noise = RNG.normal(1, 0.12, len(dates)).clip(0.5, 1.6)
            spend = budget * share * season * noise
            cpc_t = cpc * RNG.normal(1, 0.08, len(dates)).clip(0.7, 1.4)
            clicks = (spend / cpc_t).round()
            impressions = (clicks / (ctr * RNG.normal(1, 0.08, len(dates)).clip(0.7, 1.3))).round()
            leads = RNG.binomial(clicks.astype(int), np.clip(lead_r * drift, 0, 1))
            conversions = RNG.binomial(leads, np.clip(conv_r, 0, 1))
            revenue = conversions * aov * RNG.normal(1, 0.10, len(dates)).clip(0.6, 1.5)
            rows.append(pd.DataFrame({
                "date": dates, "channel": channel, "campaign": camp, "region": region,
                "spend": spend.round(2), "impressions": impressions.astype(int),
                "clicks": clicks.astype(int), "leads": leads,
                "conversions": conversions, "revenue": revenue.round(2),
            }))
    return pd.concat(rows, ignore_index=True).sort_values(["date", "channel", "campaign"])


if __name__ == "__main__":
    out = Path(__file__).resolve().parents[1] / "data" / "marketing_campaigns.csv"
    df = generate()
    df.to_csv(out, index=False)
    print(f"{len(df):,} lignes écrites dans {out}")
