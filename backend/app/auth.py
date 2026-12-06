"""Comptes utilisateurs et sessions. Mots de passe hachés avec PBKDF2 (bibliothèque standard)."""
import hashlib
import hmac
import secrets
from datetime import datetime

from fastapi import Header, HTTPException
from sqlalchemy import delete, insert, select

from .db import sessions_t, utilisateurs_t
from .etat import etat

ITERATIONS = 200_000


def hacher(mot_de_passe: str) -> str:
    sel = secrets.token_bytes(16)
    empreinte = hashlib.pbkdf2_hmac("sha256", mot_de_passe.encode("utf-8"), sel, ITERATIONS)
    return f"{sel.hex()}${empreinte.hex()}"


def verifier(mot_de_passe: str, stocke: str) -> bool:
    sel_hex, empreinte_hex = stocke.split("$")
    essai = hashlib.pbkdf2_hmac("sha256", mot_de_passe.encode("utf-8"),
                                bytes.fromhex(sel_hex), ITERATIONS)
    return hmac.compare_digest(essai.hex(), empreinte_hex)


def creer_utilisateur(moteur, email: str, nom: str, mot_de_passe: str) -> None:
    with moteur.begin() as c:
        c.execute(delete(utilisateurs_t).where(utilisateurs_t.c.email == email))
        c.execute(insert(utilisateurs_t).values(
            email=email, nom=nom, mot_de_passe=hacher(mot_de_passe)))


def connecter(email: str, mot_de_passe: str):
    """Renvoie un jeton de session si les identifiants sont corrects, sinon None."""
    with etat["moteur"].begin() as c:
        ligne = c.execute(select(utilisateurs_t).where(utilisateurs_t.c.email == email)).mappings().first()
        if ligne is None or not verifier(mot_de_passe, ligne["mot_de_passe"]):
            return None
        jeton = secrets.token_urlsafe(32)
        c.execute(insert(sessions_t).values(
            token=jeton, utilisateur_email=email, cree_le=datetime.now()))
    return {"token": jeton, "email": ligne["email"], "nom": ligne["nom"]}


def deconnecter(jeton: str) -> None:
    with etat["moteur"].begin() as c:
        c.execute(delete(sessions_t).where(sessions_t.c.token == jeton))


def exige_session(authorization: str | None = Header(default=None)):
    """Dépendance FastAPI : refuse l'accès sans jeton valide."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Connexion requise")
    jeton = authorization[7:]
    with etat["moteur"].connect() as c:
        ligne = c.execute(select(sessions_t.c.utilisateur_email)
                          .where(sessions_t.c.token == jeton)).first()
    if ligne is None:
        raise HTTPException(401, "Session expirée, reconnectez-vous")
    return ligne[0]
