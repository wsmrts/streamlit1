"""
Contenu du CV / portfolio - A MODIFIER ICI uniquement.
Tout ce qui est marqué « À compléter » est un emplacement réservé : remplacez-le par vos vraies informations.
La page CV (tabs/cv.py) se met à jour automatiquement.
"""

PROFILE = {
    "name": "Wassim SARRAD MOHAMED",
    "title": "Data Analyst - Marketing & Open Data",           # À compléter / ajuster
    "location": "Île-de-France, France",                        # À compléter
    "summary": (
        "Analyste de données orienté marketing : collecte, nettoyage et visualisation de données "
        "pour piloter la performance des campagnes (ROAS, CPA, conversion). "
        "Je conçois des tableaux de bord interactifs en Python et Streamlit."   # À compléter / ajuster
    ),
    "linkedin": "https://www.linkedin.com/in/votre-nom",        # À compléter
    "phone": "+33 6 12 34 56 78",                               # À compléter
    "email": "prenom.nom@exemple.fr",                           # À compléter
    "github": "",                                               # optionnel : https://github.com/...
}

# Niveau de 0 à 100
SKILLS = {
    "Python (pandas, numpy)": 75,
    "Streamlit / Altair": 70,
    "Analyse marketing (KPI, ROAS, CPA)": 70,
    "SQL": 60,
    "Excel / Power BI": 65,
    "Communication des résultats": 75,
}

EXPERIENCES = [  # À compléter : poste, structure, période, missions
    {"role": "Poste / stage / alternance", "org": "Entreprise", "period": "AAAA - AAAA",
     "bullets": ["Mission 1 : décrire le résultat obtenu, chiffré si possible",
                 "Mission 2 : outils utilisés (Python, SQL, Power BI...)"]},
]

EDUCATION = [  # À compléter
    {"title": "Diplôme / formation en cours", "school": "Établissement", "period": "AAAA - AAAA",
     "detail": "Spécialité, cours principaux, projets."},
]

PROJECTS = [
    {"name": "Dashboard Marketing (cette application)",
     "desc": "KPI, entonnoir de conversion, ROAS par canal, saisonnalité ; données de 12 campagnes sur 10 mois.",
     "stack": "Python · Streamlit · Altair · pandas"},
    {"name": "Analyse des moissonneurs data.gouv.fr",
     "desc": "Exploration d'un export de 508 sources de données ouvertes : types, statuts, organisations.",
     "stack": "Python · pandas · Altair"},
]

LANGUAGES = {"Français": "Langue maternelle / courant", "Anglais": "À compléter (ex. B2)"}  # À compléter
