"""Appel au LLM (API Anthropic), prompts et contrôle des chiffres."""
import os
import re
import streamlit as st

MODELS = ["claude-haiku-5-5", "claude-sonnet-5-5"]

SYSTEM = (
    "Tu es analyste data marketing. Réponds en français, de façon concise. "
    "Utilise uniquement les chiffres des données fournies, sans les recalculer. "
    "Si l'information manque, dis-le. Distingue les constats des hypothèses."
)


def api_key() -> str:
    """Clé : saisie dans l'interface, sinon variable d'environnement, sinon secrets.toml."""
    typed = st.session_state.get("llm_key") or os.getenv("ANTHROPIC_API_KEY")
    if typed:
        return typed
    try:
        return st.secrets.get("ANTHROPIC_API_KEY", "")
    except FileNotFoundError:
        return ""


def ask(prompt: str, model: str, system: str = SYSTEM) -> str | None:
    """Envoie le prompt ; sans clé, l'affiche pour un copier-coller (mode démo)."""
    key = api_key()
    if not key:
        st.info("Mode démo (pas de clé API) : copiez ce prompt dans l'assistant de votre choix.")
        st.code(f"{system}\n\n{prompt}", language=None, wrap_lines=True)
        return None
    try:
        import anthropic
        with st.spinner("Le modèle rédige..."):
            msg = anthropic.Anthropic(api_key=key).messages.create(
                model=model, max_tokens=4000, system=system,
                messages=[{"role": "user", "content": prompt}])
        return "".join(b.text for b in msg.content if b.type == "text")
    except Exception as exc:  # clé invalide, réseau, quota, paquet absent
        st.error(f"Appel au LLM impossible : {exc}")
        return None


def unverified_numbers(answer: str, context: str) -> list[str]:
    """Chiffres de la réponse introuvables (même arrondis) dans les données envoyées."""
    known = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", context)]
    text = re.sub(r"(?<=\d)[ \u00a0\u202f](?=\d{3}\b)", "", answer).replace(",", ".")
    missing = []
    for raw in re.findall(r"\d+(?:\.\d+)?", text):
        decimals = len(raw.partition(".")[2])
        value = float(raw)
        if (decimals or value > 12) and not any(
                abs(k - value) <= 0.5 * 10 ** -decimals for k in known):
            missing.append(raw)
    return sorted(set(missing))
