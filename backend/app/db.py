"""Tables PostgreSQL : utilisateurs, sessions, paramètres et historique des alertes."""
from sqlalchemy import Column, DateTime, Float, Integer, MetaData, String, Table

metadata = MetaData()

parametres_t = Table(
    "parametres", metadata,
    Column("id", Integer, primary_key=True),
    Column("plein", Float, nullable=False),
    Column("creux", Float, nullable=False),
    Column("debut", Integer, nullable=False),
    Column("fin", Integer, nullable=False),
    Column("fuite_air_m3", Float, nullable=False),
    Column("pic_kwh", Float, nullable=False),
    Column("part_pct", Float, nullable=False),
)

alertes_t = Table(
    "alertes", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("dt", DateTime, nullable=False),
    Column("machine", String(100), nullable=False),
    Column("type", String(50), nullable=False),
    Column("valeur", Float),
    Column("cout", Float),
)

utilisateurs_t = Table(
    "utilisateurs", metadata,
    Column("email", String(200), primary_key=True),
    Column("nom", String(100), nullable=False),
    Column("mot_de_passe", String(300), nullable=False),
)

sessions_t = Table(
    "sessions", metadata,
    Column("token", String(100), primary_key=True),
    Column("utilisateur_email", String(200), nullable=False),
    Column("cree_le", DateTime, nullable=False),
)

DEFAUT_PARAMETRES = {
    "plein": 1.10, "creux": 0.60, "debut": 22, "fin": 6,
    "fuite_air_m3": 2.0, "pic_kwh": 120.0, "part_pct": 10.0,
}
