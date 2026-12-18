"""Génère le CV au format PDF (A4) avec ReportLab."""
import base64
import io
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.utils import ImageReader
from reportlab.platypus import HRFlowable, Image, Paragraph, SimpleDocTemplate, Table

BLEU = HexColor("#1f4e79")


def to_pdf(d: dict) -> bytes:
    s = getSampleStyleSheet()
    s["Title"].textColor = s["Heading2"].textColor = BLEU
    story = []

    def add(texte: str, style: str = "BodyText"):
        story.append(Paragraph(texte, s[style]))

    def section(titre: str):
        add(titre, "Heading2")
        story.append(HRFlowable(width="100%", color=BLEU, spaceAfter=4))

    def periode(x: dict) -> str:
        return " - ".join(escape(x[k]) for k in ("debut", "fin") if x[k])

    def entete(*parts: str) -> str:
        return " | ".join(p for p in parts if p)

    p = {k: escape(v) for k, v in d["profil"].items()}
    add(p["nom"] or "CV", "Title")
    add(entete(p["titre"], p["ville"]))
    add(entete(p["email"], p["telephone"], p["linkedin"], p["github"]))
    if d.get("photo"):  # en-tête à gauche, photo à droite
        data = base64.b64decode(d["photo"])
        w, h = ImageReader(io.BytesIO(data)).getSize()
        k = 90 / max(w, h)
        img = Image(io.BytesIO(data), width=w * k, height=h * k)
        story = [Table([[story, img]], colWidths=[A4[0] - 200, 110],
                       style=[("VALIGN", (0, 0), (-1, -1), "TOP")])]
    if p["resume"]:
        section("Profil")
        add(p["resume"])
    if d["experiences"]:
        section("Expériences")
        for x in d["experiences"]:
            add(entete(f"<b>{escape(x['poste'])}</b>", escape(x["entreprise"]), periode(x)))
            for mission in x["missions"].split(";"):
                if mission.strip():
                    story.append(Paragraph(escape(mission.strip()), s["Bullet"], bulletText="•"))
    if d["formations"]:
        section("Formation")
        for x in d["formations"]:
            add(entete(f"<b>{escape(x['diplome'])}</b>", escape(x["ecole"]), periode(x)))
            if x["details"]:
                add(escape(x["details"]))
    for titre, lignes, a, b in (("Compétences", d["competences"], "competence", "niveau"),
                                ("Langues", d["langues"], "langue", "niveau")):
        if lignes:
            section(titre)
            add(", ".join(escape(f"{x[a]} ({x[b]})" if x[b] else x[a]) for x in lignes))
    if d["projets"]:
        section("Projets")
        for x in d["projets"]:
            add(entete(f"<b>{escape(x['nom'])}</b>", escape(x["outils"])))
            add(escape(x["description"]))

    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=45, rightMargin=45,
                      topMargin=36, bottomMargin=36, title=d["profil"]["nom"]).build(story)
    return buf.getvalue()
