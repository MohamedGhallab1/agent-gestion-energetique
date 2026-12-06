"""Calculs de l'agent énergie, avec pandas. Aucune dépendance à FastAPI."""
import numpy as np
import pandas as pd

from .config import KWH_PAR_M3_AIR, SEMAINE_SIMULEE

TYPES = ["marche_hors_production", "fuite_air", "pic_consommation"]


def heures_creuses(debut, fin):
    """Liste des heures creuses, y compris si la plage traverse minuit."""
    return [h for h in range(24) if (h - debut) % 24 < (fin - debut) % 24]


def charger_reel(chemin):
    """Dataset UCI « Steel Industry Energy Consumption », pas de 15 minutes."""
    df = pd.read_csv(chemin, encoding="utf-8-sig")
    df["dt"] = pd.to_datetime(df["date"], format="%d/%m/%Y %H:%M")
    df = df.rename(columns={"Usage_kWh": "kwh", "Load_Type": "charge"})
    df["heure"] = df["dt"].dt.hour
    return df[["dt", "heure", "kwh", "charge"]]


def charger_simule(chemin):
    """Dataset simulé par machine, séparateur point-virgule."""
    df = pd.read_csv(chemin, sep=";")
    df["dt"] = pd.to_datetime(df["timestamp"], format="%Y-%m-%d %H:%M")
    df["heure"] = df["dt"].dt.hour
    df["production"] = df["production"].eq(1)
    df["flexible"] = df["flexible"].eq(1)
    df = df.rename(columns={"air_m3": "air", "gaz_m3": "gaz"})
    return df[["dt", "heure", "machine", "production", "flexible", "kwh", "air", "gaz", "anomalie"]]


def energies_semaine(sim):
    """Consommation de la semaine simulée par énergie, en kWh équivalents pour la répartition."""
    from .config import KWH_PAR_M3_AIR, KWH_PAR_M3_GAZ
    debut, fin = (pd.Timestamp(x) for x in SEMAINE_SIMULEE)
    s = sim[(sim["dt"] >= debut) & (sim["dt"] < fin)]
    electricite = float(s["kwh"].sum())
    gaz_m3 = float(s["gaz"].sum())
    air_m3 = float(s["air"].sum())
    return {
        "electricite_kwh": electricite,
        "gaz_m3": gaz_m3,
        "air_m3": air_m3,
        "repartition": {
            "electricite": electricite,
            "gaz": gaz_m3 * KWH_PAR_M3_GAZ,
            "air_comprime": air_m3 * KWH_PAR_M3_AIR,
        },
    }


def _tarif(heures, p):
    creuses = heures_creuses(p["debut"], p["fin"])
    return pd.Series(np.where(heures.isin(creuses), p["creux"], p["plein"]), index=heures.index)


def indicateurs(reel, p):
    """Pics, répartition tarifaire et économie potentielle sur l'année réelle."""
    kwh = reel["kwh"].to_numpy()
    total = float(kwh.sum())
    seuil = float(np.sort(kwh)[min(len(kwh) - 1, int(0.95 * len(kwh)))])
    creux = reel["heure"].isin(heures_creuses(p["debut"], p["fin"]))
    e_creux = float(reel.loc[creux, "kwh"].sum())
    e_plein = total - e_creux
    cout_ref = e_plein * p["plein"] + e_creux * p["creux"]
    eco = e_plein * p["part_pct"] / 100 * (p["plein"] - p["creux"])
    return {
        "total_kwh": total,
        "seuil_pic": seuil,
        "nb_pics": int((kwh > seuil).sum()),
        "kwh_plein": e_plein,
        "kwh_creux": e_creux,
        "cout_ref": cout_ref,
        "economie_an": eco,
        "economie_pct": eco / cout_ref * 100 if cout_ref else 0.0,
        "charges": {k: float(v) for k, v in reel.groupby("charge")["kwh"].sum().items()},
    }


def serie(horaire, periode, date):
    """Consommation affichée : 24 heures, 7 jours ou jours du mois."""
    d = pd.Timestamp(date)
    if periode == "jour":
        s = horaire[horaire.index.normalize() == d]
        return [{"label": f"{t.hour:02d}h", "valeur": float(v), "heure": int(t.hour)}
                for t, v in s.items()]
    if periode == "mois":
        debut = d.replace(day=1)
        fin = debut + pd.offsets.MonthBegin(1)
    else:
        debut, fin = d, d + pd.Timedelta(days=7)
    journalier = horaire[(horaire.index >= debut) & (horaire.index < fin)].resample("D").sum()
    return [{"label": t.strftime("%d/%m"), "valeur": float(v), "heure": None}
            for t, v in journalier.items()]


def facture(serie_affichee, periode, ind, p):
    """Facture estimée sur la période, en tenant compte des heures creuses."""
    if periode == "jour":
        creuses = heures_creuses(p["debut"], p["fin"])
        return float(sum(s["valeur"] * (p["creux"] if s["heure"] in creuses else p["plein"])
                         for s in serie_affichee))
    total = sum(s["valeur"] for s in serie_affichee)
    part_creux = ind["kwh_creux"] / ind["total_kwh"]
    return float(total * ((1 - part_creux) * p["plein"] + part_creux * p["creux"]))


def detecter(sim, p):
    """Alertes : marche hors production, fuite d'air et pic de consommation."""
    tarif = _tarif(sim["heure"], p)
    hors = ~sim["production"]
    kwh, air = sim["kwh"], sim["air"]
    m1 = hors & (kwh > 0.5)
    m2 = hors & (air > p["fuite_air_m3"])
    m3 = kwh > p["pic_kwh"]

    def bloc(masque, type_, valeur, cout):
        b = sim.loc[masque, ["dt", "machine"]].copy()
        b["type"] = type_
        b["valeur"] = valeur[masque].round(2)
        b["cout"] = cout[masque].round(2)
        return b

    blocs = [
        bloc(m1, "marche_hors_production", kwh, kwh * tarif),
        bloc(m2, "fuite_air", air, air * KWH_PAR_M3_AIR * tarif),
        bloc(m3, "pic_consommation", kwh, (kwh - p["pic_kwh"]) * tarif),
    ]
    return pd.concat(blocs).sort_values(["dt", "machine"]).reset_index(drop=True)


def alertes_semaine(sim, p):
    debut, fin = (pd.Timestamp(x) for x in SEMAINE_SIMULEE)
    return detecter(sim[(sim["dt"] >= debut) & (sim["dt"] < fin)], p)


def evaluer(sim, alertes):
    """Précision et rappel par type, comparés à la colonne anomalie sur l'année."""
    resultats = {}
    for t in TYPES:
        drapeaux = (alertes.loc[alertes["type"] == t, ["dt", "machine"]]
                    .drop_duplicates().assign(pred=True))
        m = sim[["dt", "machine", "anomalie"]].merge(drapeaux, on=["dt", "machine"], how="left")
        pred = m["pred"].fillna(False).astype(bool).to_numpy()
        vrai = (sim["anomalie"] == t).to_numpy()
        tp = int((pred & vrai).sum())
        fp = int((pred & ~vrai).sum())
        fn = int((~pred & vrai).sum())
        resultats[t] = {
            "vrais_positifs": tp,
            "faux_positifs": fp,
            "faux_negatifs": fn,
            "precision": tp / (tp + fp) if tp + fp else 0.0,
            "rappel": tp / (tp + fn) if tp + fn else 0.0,
        }
    return resultats


def pilotage(sim, p):
    """Déplace les charges flexibles hors production vers les heures creuses."""
    tarif = _tarif(sim["heure"], p)
    avant = float((sim["kwh"] * tarif).sum())
    deplacable = (sim["flexible"] & ~sim["production"]
                  & ~sim["heure"].isin(heures_creuses(p["debut"], p["fin"])))
    kwh_dep = float(sim.loc[deplacable, "kwh"].sum())
    apres = avant - kwh_dep * (p["plein"] - p["creux"])
    return {"cout_avant": avant, "cout_apres": apres,
            "economie": avant - apres, "kwh_deplace": kwh_dep}


def recommandations(alertes, p):
    reco = []
    pics = alertes[alertes["type"] == "pic_consommation"]
    if not pics.empty:
        top = pics["machine"].value_counts().index[0]
        reco.append(f"Vérifier la machine « {top} » : {int((pics['machine'] == top).sum())} pic(s) cette semaine.")
    if (alertes["type"] == "fuite_air").any():
        reco.append("Vérifier les fuites d'air détectées sur le réseau d'air comprimé.")
    reco.append(f"Décaler {p['part_pct']:.0f} % de la consommation en heures pleines vers les heures creuses.")
    return reco
