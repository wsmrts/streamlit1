"""Onglet CV : formulaire modifiable et export PDF. Valeurs de départ dans cv_data.py."""
import base64
import io
import json
import pandas as pd
import streamlit as st
from PIL import Image, ImageOps

import cv_data as cv
from src.cv_pdf import to_pdf

COLONNES = {
    "experiences": ["poste", "entreprise", "debut", "fin", "missions"],
    "formations": ["diplome", "ecole", "debut", "fin", "details"],
    "competences": ["competence", "niveau"],
    "langues": ["langue", "niveau"],
    "projets": ["nom", "description", "outils"],
}
TITRES = {"experiences": "Expériences (séparez les missions par « ; »)", "formations": "Formation",
          "competences": "Compétences", "langues": "Langues", "projets": "Projets"}


def _depart() -> dict:
    """Valeurs initiales ; les exemples de cv_data.py ne sont pas repris."""
    p = cv.PROFILE
    exemples = ("votre-nom", "exemple.fr", "12 34 56 78")
    profil = {"nom": p["name"], "titre": p["title"], "ville": p["location"], "email": p["email"],
              "telephone": p["phone"], "linkedin": p["linkedin"], "github": p["github"],
              "resume": p["summary"]}
    return {
        "profil": {k: "" if any(e in v for e in exemples) else v for k, v in profil.items()},
        "experiences": [], "formations": [],
        "competences": [{"competence": k, "niveau": ""} for k in cv.SKILLS],
        "langues": [{"langue": "Français", "niveau": "Courant"}],
        "projets": [{"nom": x["name"], "description": x["desc"], "outils": x["stack"]} for x in cv.PROJECTS],
    }


def _photo(fichier) -> str:
    """Redresse, réduit et encode la photo (JPEG sur fond blanc, en base64)."""
    img = ImageOps.exif_transpose(Image.open(fichier)).convert("RGBA")
    img.thumbnail((600, 600))
    fond = Image.new("RGB", img.size, "white")
    fond.paste(img, mask=img)
    buf = io.BytesIO()
    fond.save(buf, "JPEG", quality=90)
    return base64.b64encode(buf.getvalue()).decode()


def render() -> None:
    st.header("Mon CV")
    st.caption("Remplissez les champs, ajoutez des lignes aux tableaux (+), puis téléchargez le PDF. "
               "Sauvegardez vos données : elles sont perdues si la page est rechargée.")
    fichier = st.file_uploader("Recharger une sauvegarde (.json)", type="json", key="cv_import")
    if fichier and fichier.file_id != st.session_state.get("cv_file"):
        try:
            data = json.loads(fichier.getvalue())
            assert set(data) >= set(COLONNES) | {"profil"}
            st.session_state.update(cv_base=data, cv_file=fichier.file_id,
                                    cv_v=st.session_state.get("cv_v", 0) + 1)
        except (ValueError, AssertionError, TypeError):
            st.error("Ce fichier n'est pas une sauvegarde de CV.")
    base = st.session_state.setdefault("cv_base", _depart())
    v = st.session_state.get("cv_v", 0)  # change de clé après un import

    d = {"profil": {}}
    d["photo"] = base.get("photo", "")
    image = st.file_uploader("Photo (JPG ou PNG)", type=["jpg", "jpeg", "png"], key=f"cv_photo_{v}")
    if image:
        try:
            d["photo"] = _photo(image)
        except OSError:
            st.error("Image illisible.")
    if d["photo"]:
        if st.checkbox("Ne pas mettre de photo", key=f"cv_sans_{v}"):
            d["photo"] = ""
        else:
            st.image(base64.b64decode(d["photo"]), width=130)
    cols = st.columns(2)
    champs = ["nom", "titre", "ville", "email", "telephone", "linkedin", "github"]
    for i, champ in enumerate(champs):
        d["profil"][champ] = cols[i % 2].text_input(
            champ.capitalize(), base["profil"].get(champ, ""), key=f"cv_{champ}_{v}")
    d["profil"]["resume"] = st.text_area("Résumé", base["profil"].get("resume", ""), key=f"cv_resume_{v}")

    for nom, colonnes in COLONNES.items():
        st.subheader(TITRES[nom])
        table = st.data_editor(
            pd.DataFrame(base[nom], columns=colonnes, dtype="object"), num_rows="dynamic",
            hide_index=True, key=f"cv_{nom}_{v}",
            column_config={c: st.column_config.TextColumn(c.capitalize()) for c in colonnes})
        lignes = table.fillna("").astype(str).to_dict("records")
        d[nom] = [x for x in lignes if x[colonnes[0]].strip()]  # 1re colonne obligatoire

    fichier_nom = "CV_" + d["profil"]["nom"].strip().replace(" ", "_")
    c1, c2 = st.columns(2)
    try:
        c1.download_button("📄 Télécharger en PDF", to_pdf(d), file_name=f"{fichier_nom}.pdf",
                           mime="application/pdf", type="primary")
    except Exception as exc:  # ex. bloc trop long pour une page
        c1.error(f"PDF impossible à générer : {exc}")
    c2.download_button("💾 Sauvegarder mes données", json.dumps(d, ensure_ascii=False),
                       file_name=f"{fichier_nom}.json", mime="application/json")
