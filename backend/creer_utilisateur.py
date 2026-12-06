"""Crée ou remplace un compte utilisateur.

Usage :  py creer_utilisateur.py email@exemple.com "Nom Prénom" "mot_de_passe"
"""
import sys

from sqlalchemy import create_engine

from app.auth import creer_utilisateur
from app.config import DATABASE_URL
from app.db import metadata

if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit('Usage : py creer_utilisateur.py email "Nom" "mot_de_passe"')
    email, nom, mdp = sys.argv[1], sys.argv[2], sys.argv[3]
    moteur = create_engine(DATABASE_URL)
    metadata.create_all(moteur)
    creer_utilisateur(moteur, email, nom, mdp)
    print(f"Compte créé pour {email}")
