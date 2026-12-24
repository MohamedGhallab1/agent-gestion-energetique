# EnergyPilot : gestion énergétique d'usine

Application complète : une interface React (Tailwind CSS, Recharts), une API Python (FastAPI, pandas), une base PostgreSQL et un assistant IA qui utilise Ollama en local, avec un repli sur des règles si Ollama n'est pas lancé.

## Architecture

| Partie | Technologie | Dossier |
|---|---|---|
| Interface | React, Tailwind CSS | `frontend/` |
| Graphiques | Recharts | `frontend/src/App.jsx` |
| Backend | Python, FastAPI | `backend/app/main.py` |
| Analyse de données | pandas, numpy | `backend/app/analyse.py` |
| Base de données | PostgreSQL (SQLAlchemy) | `backend/app/db.py` |
| Agent IA | Ollama + modèle local, repli sur règles | `backend/app/ia.py` |
| Export | CSV et TXT | `backend/app/main.py` |

## Prérequis

- Python 3.10 ou plus récent
- Node.js 18 ou plus récent
- PostgreSQL 14 ou plus récent
- Facultatif : Ollama, avec un modèle téléchargé (par exemple `ollama pull llama3.2`)

## Données

Placez ces deux fichiers dans le dossier `data/` :
- `steel.csv` : dataset réel UCI « Steel Industry Energy Consumption ». À télécharger sur https://archive.ics.uci.edu/dataset/851.
- `dataset_energie_annuel.csv` : dataset simulé par machine, déjà fourni.

## Base de données

Créez un utilisateur et une base :

```sql
CREATE USER energypilot WITH PASSWORD 'energypilot';
CREATE DATABASE energypilot OWNER energypilot;
```

Les tables sont créées automatiquement au démarrage de l'API. La chaîne de connexion se modifie avec la variable `DATABASE_URL`.

## Lancement

**1. Backend**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

L'API est documentée automatiquement sur http://localhost:8000/docs.

**2. Frontend** (dans un autre terminal)

```bash
cd frontend
npm install
npm run dev
```

Ouvrez http://localhost:5173.

**3. Assistant IA (facultatif)**

Lancez Ollama, puis téléchargez un modèle. Si Ollama n'est pas accessible, l'assistant répond automatiquement par règles, et l'interface l'indique.

## Tests

```bash
cd backend
python -m unittest -v tests.test_api
```

Les tests utilisent une base séparée, définie par `DATABASE_URL`. Ils vérifient les calculs (total, pics, économie, évaluation de la détection) et les endpoints de l'API.

## Hypothèses

- Tarifs d'exemple : 1,10 DH/kWh en heures pleines, 0,60 DH/kWh en heures creuses, et heures creuses de 22h à 6h. Ils se modifient dans l'onglet Paramètres.
- Énergie pour produire 1 m³ d'air comprimé : 0,1 kWh, pour estimer le coût des fuites.
- Le pilotage est une simulation : aucune commande n'est envoyée aux équipements.
- Le dataset réel ne contient ni détail par machine, ni air comprimé, ni gaz. Les alertes par machine viennent donc du dataset simulé.

## Résultats connus

- Données réelles 2018 : 959 637 kWh, 1 751 intervalles en pic (seuil 99 kWh), économie de 44 482 DH par an si 10 % des heures pleines sont décalées.
- Détection sur données simulées : bons rappels pour les pics (0,75) et les fuites d'air (1,00). La précision des marches hors production reste faible (0,26), car la consommation normale du chauffage et de l'éclairage est signalée. C'est une limite connue.

## Limites

- Pas de télérelève réelle : les données sont lues depuis des fichiers CSV.
- Pas de modélisation du stockage ni de suivi des objectifs de réduction.
- Pas d'authentification.
- Seuils fixes, à ajuster selon les équipements.

## Lancer avec Docker

Prérequis : Docker Desktop.

```bash
docker compose up --build
```

Trois conteneurs démarrent : PostgreSQL (`db`), l'API FastAPI (`backend`) et l'interface (`frontend`).

1. Ouvrez http://localhost:8080.
2. Créez votre compte une fois, dans un autre terminal :

```bash
docker compose exec backend python creer_utilisateur.py votre@email.com "Votre Nom" "votre_mot_de_passe"
```

Pour arrêter : `docker compose down`. Pour effacer aussi la base : `docker compose down -v`.

L'assistant utilise Ollama s'il tourne sur la machine hôte (port 11434). Sinon il répond par règles.
