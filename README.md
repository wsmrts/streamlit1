# Dashboard Marketing & Open Data - Wassim SARRAD MOHAMED

Application Streamlit en 4 onglets.

| Onglet | Fichier | Contenu |
|---|---|---|
| Marketing | `tabs/marketing.py` | KPI (ROAS, CPA, CTR...), entonnoir, canaux, campagnes, saisonnalité |
| Open Data | `tabs/harvest.py` | Export data.gouv.fr (508 moissonneurs) |
| Atelier | `tabs/atelier.py` | Prise en main : tableau, courbes, carte, widgets, import CSV |
| CV | `tabs/cv.py` | CV / portfolio, contenu dans `cv_data.py` |

## Lancer
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Structure
```
app.py                  point d'entrée
cv_data.py              contenu du CV (à compléter)
requirements.txt
data/
  harvest_export.csv        fichier fourni (data.gouv.fr)
  marketing_campaigns.csv   données marketing synthétiques
src/
  generate_marketing_data.py  génère le CSV marketing (seed fixe)
  utils.py                    fonctions communes
tabs/                   un module par onglet
```

## Données marketing
Jeu **synthétique** et reproductible (`python src/generate_marketing_data.py`) :
12 campagnes (Google Ads, Meta, LinkedIn, TikTok, Email, SEO, Affiliation, Display) x 5 régions,
du 01/01 au 31/10/2026. Colonnes : `date, channel, campaign, region, spend, impressions, clicks, leads, conversions, revenue`.
Pour utiliser un vrai jeu de données (ex. Kaggle), gardez les mêmes noms de colonnes.

## Onglet IA & LLM (`tabs/ia.py`)
Assistant d'analyse avec contrôle des chiffres, générateur d'annonces, détection d'anomalies,
simulation de budget et test A/B. Clé API : champ dans l'onglet ou variable `ANTHROPIC_API_KEY`.
Sans clé, le prompt est affiché pour être copié à la main.
