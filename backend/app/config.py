"""Configuration, lue depuis les variables d'environnement avec des valeurs par défaut."""
import os
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]  # dossier energypilot/

DATA_REEL = Path(os.getenv("DATA_REEL", RACINE / "data" / "steel.csv"))
DATA_SIMULE = Path(os.getenv("DATA_SIMULE", RACINE / "data" / "dataset_energie_annuel.csv"))

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://energypilot:energypilot@localhost:5432/energypilot",
)

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODELE = os.getenv("OLLAMA_MODELE", "llama3.2")

# Hypothèse : énergie nécessaire pour produire 1 m³ d'air comprimé (kWh/m³)
KWH_PAR_M3_AIR = 0.1

# Hypothèse : pouvoir calorifique du gaz naturel (kWh par m³), pour comparer gaz et électricité
KWH_PAR_M3_GAZ = 10.0

# Semaine affichée pour les alertes sur les données simulées [début, fin[
SEMAINE_SIMULEE = ("2026-06-01", "2026-06-08")
