"""Tests de l'API et des calculs. Lancement : python -m unittest -v (depuis backend/)."""
import os
import unittest
from pathlib import Path

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://energypilot:energypilot@localhost:5432/energypilot_test")
os.environ["OLLAMA_URL"] = "http://127.0.0.1:9"  # force le repli sur les règles

from fastapi.testclient import TestClient  # noqa: E402

from app import analyse  # noqa: E402
from app.config import DATA_REEL, DATA_SIMULE  # noqa: E402
from app import auth  # noqa: E402
from app.etat import etat  # noqa: E402
from app.main import app  # noqa: E402

DEFAUT = {"plein": 1.10, "creux": 0.60, "debut": 22, "fin": 6,
          "fuite_air_m3": 2.0, "pic_kwh": 120.0, "part_pct": 10.0}


class TestCalculs(unittest.TestCase):
    """Mêmes chiffres que l'analyse précédente en ligne de commande."""

    @classmethod
    def setUpClass(cls):
        cls.reel = analyse.charger_reel(DATA_REEL)
        cls.ind = analyse.indicateurs(cls.reel, DEFAUT)

    def test_total_et_pics(self):
        self.assertAlmostEqual(self.ind["total_kwh"], 959637, delta=1)
        self.assertEqual(self.ind["nb_pics"], 1751)
        self.assertAlmostEqual(self.ind["seuil_pic"], 99.04, places=2)

    def test_economie(self):
        self.assertAlmostEqual(self.ind["economie_an"], 44482, delta=1)
        self.assertAlmostEqual(self.ind["cout_ref"], 1020604, delta=1)

    def test_heures_creuses_traversent_minuit(self):
        self.assertEqual(sorted(analyse.heures_creuses(22, 6)), [0, 1, 2, 3, 4, 5, 22, 23])

    def test_detection_et_evaluation_sur_simule(self):
        sim = analyse.charger_simule(DATA_SIMULE)
        alertes = analyse.detecter(sim, DEFAUT)
        res = analyse.evaluer(sim, alertes)
        self.assertAlmostEqual(res["pic_consommation"]["rappel"], 0.75, places=2)
        self.assertAlmostEqual(res["fuite_air"]["rappel"], 1.0, places=2)


class TestApi(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.client.__enter__()
        auth.creer_utilisateur(etat["moteur"], "test@energypilot.local", "Test", "secret123")
        r = cls.client.post("/api/connexion",
                            json={"email": "test@energypilot.local", "mot_de_passe": "secret123"})
        cls.h = {"Authorization": f"Bearer {r.json()['token']}"}

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)

    def test_connexion_refusee_avec_mauvais_mot_de_passe(self):
        r = self.client.post("/api/connexion",
                             json={"email": "test@energypilot.local", "mot_de_passe": "faux"})
        self.assertEqual(r.status_code, 401)

    def test_routes_protegees_sans_jeton(self):
        self.assertEqual(self.client.get("/api/tableau-de-bord").status_code, 401)
        self.assertEqual(self.client.get("/api/alertes").status_code, 401)

    def test_jeton_invalide_refuse(self):
        r = self.client.get("/api/parametres", headers={"Authorization": "Bearer inconnu"})
        self.assertEqual(r.status_code, 401)

    def test_deconnexion_invalide_le_jeton(self):
        r = self.client.post("/api/connexion",
                             json={"email": "test@energypilot.local", "mot_de_passe": "secret123"})
        jeton = {"Authorization": f"Bearer {r.json()['token']}"}
        self.assertEqual(self.client.get("/api/moi", headers=jeton).status_code, 200)
        self.client.post("/api/deconnexion", headers=jeton)
        self.assertEqual(self.client.get("/api/moi", headers=jeton).status_code, 401)

    def test_energies_repartition(self):
        corps = self.client.get("/api/tableau-de-bord", params={"periode": "semaine", "date": "2018-02-05"},
                                headers=self.h).json()
        self.assertEqual(set(corps["energies"]), {"electricite", "gaz", "air_comprime"})
        self.assertGreater(corps["kpi"]["gaz_m3"], 0)

    def test_sante(self):
        r = self.client.get("/api/sante")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["donnees_reelles"])
        self.assertTrue(r.json()["donnees_simulees"])

    def test_parametres_aller_retour(self):
        self.client.put("/api/parametres", json={**DEFAUT, "plein": 1.20}, headers=self.h)
        self.assertEqual(self.client.get("/api/parametres", headers=self.h).json()["plein"], 1.20)
        self.client.put("/api/parametres", json=DEFAUT, headers=self.h)
        self.assertEqual(self.client.get("/api/parametres", headers=self.h).json()["plein"], 1.10)

    def test_parametres_invalides_refuses(self):
        r = self.client.put("/api/parametres", json={**DEFAUT, "debut": 30}, headers=self.h)
        self.assertEqual(r.status_code, 422)

    def test_tableau_de_bord_semaine(self):
        r = self.client.get("/api/tableau-de-bord", params={"periode": "semaine", "date": "2018-02-05"}, headers=self.h)
        self.assertEqual(r.status_code, 200)
        corps = r.json()
        self.assertEqual(len(corps["serie"]), 7)
        self.assertGreater(corps["kpi"]["consommation"], 0)
        self.assertIn("charges", corps)
        self.assertTrue(corps["recommandations"])

    def test_tableau_de_bord_jour_a_24_heures(self):
        corps = self.client.get("/api/tableau-de-bord",
                                params={"periode": "jour", "date": "2018-02-05"}, headers=self.h).json()
        self.assertEqual(len(corps["serie"]), 24)

    def test_alertes_enregistrees_et_export(self):
        alertes = self.client.get("/api/alertes", headers=self.h).json()
        self.assertGreater(len(alertes), 0)
        csv = self.client.get("/api/alertes/export.csv", headers=self.h)
        self.assertEqual(csv.status_code, 200)
        self.assertTrue(csv.text.startswith("dt;machine;type;valeur;cout"))

    def test_rapport(self):
        r = self.client.get("/api/rapport.txt", headers=self.h)
        self.assertEqual(r.status_code, 200)
        self.assertIn("RAPPORT ÉNERGIE", r.text)

    def test_evaluation_trois_types(self):
        corps = self.client.get("/api/evaluation", headers=self.h).json()
        self.assertEqual(set(corps), {"marche_hors_production", "fuite_air", "pic_consommation"})

    def test_assistant_repli_sur_regles(self):
        r = self.client.post("/api/assistant",
                             json={"question": "Pourquoi ma consommation a augmenté hier ?", "date": "2018-02-05"}, headers=self.h)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["moteur"], "regles")
        self.assertIn("kWh", r.json()["reponse"])


if __name__ == "__main__":
    unittest.main()
