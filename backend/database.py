
from pathlib import Path
import os
import shutil

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Chemin principal du projet
BASE_DIR = Path(__file__).resolve().parent.parent

# Utiliser un chemin configurable en production. La base seed ne contient que
# les données de démonstration publiques (entreprises et offres).
SEED_DB_PATH = BASE_DIR / "database" / "plateforme_opportunites_maroc_seed.db"
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
USING_POSTGRES = bool(DATABASE_URL)

if USING_POSTGRES:
    # psycopg 3 est le pilote PostgreSQL installé pour les déploiements.
    if DATABASE_URL.startswith("postgres://"):
        DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
    elif DATABASE_URL.startswith("postgresql://"):
        DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,
        pool_size=2,
        max_overflow=0,
    )
else:
    DB_PATH = Path(os.getenv(
        "DATABASE_PATH",
        str(BASE_DIR / "database" / "plateforme_opportunites_maroc.db"),
    ))
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not DB_PATH.exists() and SEED_DB_PATH.exists():
        shutil.copyfile(SEED_DB_PATH, DB_PATH)
    DATABASE_URL = f"sqlite:///{DB_PATH.as_posix()}"
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False},
    )

# Création des sessions
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# Base commune pour les futurs modèles
Base = declarative_base()


# Fonction de connexion utilisée par FastAPI
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
