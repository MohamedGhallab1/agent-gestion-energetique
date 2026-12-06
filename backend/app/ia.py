"""Assistant énergétique : Ollama en local si disponible, sinon règles de secours."""
import json
import re

import httpx

from .config import OLLAMA_MODELE, OLLAMA_URL


def _nombre(x):
    return f"{x:,.0f}".replace(",", " ")


def regles(question, f):
    q = question.lower()
    if "augment" in q or "hier" in q:
        return (f"Le {f['date']}, la consommation est de {_nombre(f['kwh_jour'])} kWh, "
                f"contre {_nombre(f['kwh_veille'])} kWh la veille "
                f"({f['variation_pct']:+.1f} %). Regardez les pics horaires dans l'onglet Consommation.")
    if "économ" in q or "econom" in q:
        return (f"L'économie potentielle est estimée à {_nombre(f['economie_mois'])} DH par mois, "
                f"selon la part décalée réglée dans les paramètres.")
    if "alerte" in q or "pic" in q:
        return (f"Il y a {f['alertes_a_traiter']} alerte(s) à traiter sur la semaine simulée. "
                f"Les pics sont critiques, les fuites d'air sont moyennes.")
    return ("Je peux vous renseigner sur la consommation d'une journée, les alertes et les économies. "
            "Essayez : « Pourquoi ma consommation a augmenté hier ? »")


def _fiable(texte):
    """Refuse les réponses sans chiffre arrondi, ou avec des décimales brutes (ex. 732,2338805)."""
    if not re.search(r"\d", texte):
        return False
    return not re.search(r"\d[.,]\d{3,}", texte)


def repondre(question, f):
    """Tente Ollama. Repli sur les règles si Ollama est absent ou si la réponse n'est pas fiable."""
    prompt = (
        "Tu es l'assistant énergétique d'une usine. Réponds en français, en trois phrases au maximum. "
        "Utilise uniquement les chiffres ci-dessous, tels quels, sans les modifier ni en inventer. "
        "Arrondis les valeurs à l'entier ou à une décimale.\n"
        f"Chiffres : {json.dumps(f, ensure_ascii=False)}\n"
        f"Question : {question}"
    )
    try:
        r = httpx.post(f"{OLLAMA_URL}/api/generate",
                       json={"model": OLLAMA_MODELE, "prompt": prompt, "stream": False,
                             "options": {"temperature": 0.2}},
                       timeout=30)
        r.raise_for_status()
        texte = r.json()["response"].strip()
        if _fiable(texte):
            return {"reponse": texte, "moteur": "ollama"}
    except Exception:
        pass
    return {"reponse": regles(question, f), "moteur": "regles"}
