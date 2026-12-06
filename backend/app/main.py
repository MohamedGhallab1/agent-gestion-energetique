"""API FastAPI d'EnergyPilot : connexion, tableau de bord, alertes, paramètres, rapport et assistant."""
from contextlib import asynccontextmanager

import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse, Response
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, delete, insert, select, update

from . import analyse, auth, ia
from .config import DATA_REEL, DATA_SIMULE, DATABASE_URL
from .db import DEFAUT_PARAMETRES, alertes_t, metadata, parametres_t, utilisateurs_t
from .etat import etat


@asynccontextmanager
async def cycle_de_vie(app):
    moteur = create_engine(DATABASE_URL)
    metadata.create_all(moteur)
    with moteur.begin() as c:
        if c.execute(select(parametres_t.c.id)).first() is None:
            c.execute(insert(parametres_t).values(id=1, **DEFAUT_PARAMETRES))
    etat["moteur"] = moteur
    etat["reel"] = analyse.charger_reel(DATA_REEL) if DATA_REEL.exists() else None
    etat["horaire"] = (etat["reel"].set_index("dt")["kwh"].resample("h").sum()
                       if etat["reel"] is not None else None)
    etat["simule"] = analyse.charger_simule(DATA_SIMULE) if DATA_SIMULE.exists() else None
    yield
    moteur.dispose()


app = FastAPI(title="EnergyPilot API", lifespan=cycle_de_vie)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

proteger = [Depends(auth.exige_session)]
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]


class Connexion(BaseModel):
    email: str
    mot_de_passe: str


class Parametres(BaseModel):
    plein: float = Field(ge=0)
    creux: float = Field(ge=0)
    debut: int = Field(ge=0, le=23)
    fin: int = Field(ge=0, le=23)
    fuite_air_m3: float = Field(ge=0)
    pic_kwh: float = Field(ge=0)
    part_pct: float = Field(ge=0, le=100)


class Question(BaseModel):
    question: str
    date: str = "2018-02-05"


def _exige(cle):
    if etat.get(cle) is None:
        raise HTTPException(404, "Données absentes : placez le fichier dans le dossier data/.")


def _parametres():
    with etat["moteur"].connect() as c:
        ligne = c.execute(select(parametres_t).where(parametres_t.c.id == 1)).mappings().first()
    return {k: ligne[k] for k in DEFAUT_PARAMETRES}


def _alertes_df():
    _exige("simule")
    return analyse.alertes_semaine(etat["simule"], _parametres())


def _stocker(df):
    lignes = [
        {"dt": t.to_pydatetime(), "machine": m, "type": ty, "valeur": float(v), "cout": float(c)}
        for t, m, ty, v, c in df[["dt", "machine", "type", "valeur", "cout"]].itertuples(index=False, name=None)
    ]
    with etat["moteur"].begin() as c:
        c.execute(delete(alertes_t))
        if lignes:
            c.execute(insert(alertes_t), lignes)


def _enregistrements(df):
    return df.assign(dt=df["dt"].dt.strftime("%Y-%m-%d %H:%M")).to_dict("records")


# ---------- Public ----------

@app.get("/api/sante")
def sante():
    return {
        "statut": "ok",
        "donnees_reelles": etat.get("reel") is not None,
        "donnees_simulees": etat.get("simule") is not None,
    }


@app.post("/api/connexion")
def connexion(c: Connexion):
    resultat = auth.connecter(c.email.strip().lower(), c.mot_de_passe)
    if resultat is None:
        raise HTTPException(401, "Email ou mot de passe incorrect")
    return resultat


@app.post("/api/deconnexion")
def deconnexion(authorization: str | None = Header(default=None), email: str = Depends(auth.exige_session)):
    auth.deconnecter(authorization[7:])
    return {"statut": "déconnecté"}


@app.get("/api/moi", dependencies=proteger)
def moi(email: str = Depends(auth.exige_session)):
    with etat["moteur"].connect() as c:
        ligne = c.execute(select(utilisateurs_t.c.email, utilisateurs_t.c.nom)
                          .where(utilisateurs_t.c.email == email)).mappings().first()
    return dict(ligne)


# ---------- Protégé ----------

@app.get("/api/parametres", dependencies=proteger)
def lire_parametres():
    return _parametres()


@app.put("/api/parametres", dependencies=proteger)
def ecrire_parametres(p: Parametres):
    with etat["moteur"].begin() as c:
        c.execute(update(parametres_t).where(parametres_t.c.id == 1).values(**p.model_dump()))
    return p


@app.get("/api/tableau-de-bord", dependencies=proteger)
def tableau_de_bord(periode: str = "semaine", date: str = "2018-02-05"):
    _exige("reel")
    p = _parametres()
    ind = analyse.indicateurs(etat["reel"], p)
    serie = analyse.serie(etat["horaire"], periode, date)
    alertes = _alertes_df() if etat.get("simule") is not None else None
    a_traiter = int((alertes["type"] != "marche_hors_production").sum()) if alertes is not None else 0
    energies = analyse.energies_semaine(etat["simule"]) if etat.get("simule") is not None else None
    return {
        "kpi": {
            "consommation": sum(s["valeur"] for s in serie),
            "facture": analyse.facture(serie, periode, ind, p),
            "pics": ind["nb_pics"],
            "seuil_pic": ind["seuil_pic"],
            "alertes_a_traiter": a_traiter,
            "alertes_total": 0 if alertes is None else len(alertes),
            "gaz_m3": energies["gaz_m3"] if energies else 0.0,
        },
        "serie": serie,
        "charges": ind["charges"],
        "energies": energies["repartition"] if energies else {},
        "economie": {
            "an": ind["economie_an"],
            "mois": ind["economie_an"] / 12,
            "pct": ind["economie_pct"],
        },
        "recommandations": analyse.recommandations(alertes, p) if alertes is not None else [],
        "parametres": p,
        "periode": periode,
        "date": date,
    }


@app.get("/api/alertes", dependencies=proteger)
def lire_alertes():
    df = _alertes_df()
    _stocker(df)
    return _enregistrements(df)


@app.get("/api/evaluation", dependencies=proteger)
def evaluation():
    _exige("simule")
    p = _parametres()
    return analyse.evaluer(etat["simule"], analyse.detecter(etat["simule"], p))


@app.get("/api/alertes/export.csv", dependencies=proteger)
def exporter_alertes():
    texte = _alertes_df().assign(dt=lambda d: d["dt"].dt.strftime("%Y-%m-%d %H:%M")).to_csv(sep=";", index=False)
    return Response(texte, media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="alertes_energie.csv"'})


@app.get("/api/rapport.txt", dependencies=proteger)
def rapport():
    _exige("reel")
    p = _parametres()
    ind = analyse.indicateurs(etat["reel"], p)
    lignes = [
        "RAPPORT ÉNERGIE : EnergyPilot",
        f"Tarifs : {p['plein']:.2f} DH (heures pleines), {p['creux']:.2f} DH (heures creuses)",
        "",
        "[Données réelles, année 2018]",
        f"Énergie totale : {ind['total_kwh']:,.0f} kWh".replace(",", " "),
        f"Intervalles en pic : {ind['nb_pics']}",
        f"Économie pour {p['part_pct']:.0f} % décalé : {ind['economie_an']:,.0f} DH par an "
        f"({ind['economie_pct']:.1f} %)".replace(",", " "),
    ]
    if etat.get("simule") is not None:
        alertes = _alertes_df()
        pil = analyse.pilotage(etat["simule"], p)
        lignes += [
            "",
            "[Simulation par machine, semaine du 1er au 7 juin 2026]",
            f"Alertes : {len(alertes)}",
            f"Économie du pilotage (année simulée) : {pil['economie']:,.0f} DH".replace(",", " "),
        ]
    return PlainTextResponse("\n".join(lignes),
                             headers={"Content-Disposition": 'attachment; filename="rapport_energie.txt"'})


@app.post("/api/assistant", dependencies=proteger)
def assistant(q: Question):
    _exige("reel")
    p = _parametres()
    serie_jour = analyse.serie(etat["horaire"], "jour", q.date)
    veille = (pd.Timestamp(q.date) - pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    serie_veille = analyse.serie(etat["horaire"], "jour", veille)
    kwh_jour = sum(s["valeur"] for s in serie_jour)
    kwh_veille = sum(s["valeur"] for s in serie_veille)
    ind = analyse.indicateurs(etat["reel"], p)
    faits = {
        "date": q.date,
        "jour_de_la_semaine": JOURS[pd.Timestamp(q.date).weekday()],
        "kwh_jour": round(kwh_jour),
        "kwh_veille": round(kwh_veille),
        "variation_pct": round((kwh_jour - kwh_veille) / kwh_veille * 100, 1) if kwh_veille else 0.0,
        "economie_mois": round(ind["economie_an"] / 12),
        "alertes_a_traiter": 0,
    }
    if etat.get("simule") is not None:
        alertes = _alertes_df()
        faits["alertes_a_traiter"] = int((alertes["type"] != "marche_hors_production").sum())
    return ia.repondre(q.question, faits)
