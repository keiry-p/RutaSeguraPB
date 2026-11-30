
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.engine import URL

load_dotenv()

# Leer configuración privada desde .env
DB_PASSWORD = os.getenv("DB_PASSWORD")

if not DB_PASSWORD:
    raise RuntimeError(
        "Falta DB_PASSWORD en el archivo .env"
    )

DATABASE_URL = URL.create(
    drivername="postgresql+psycopg",
    username="rutasegura_app",
    password=DB_PASSWORD,
    host="127.0.0.1",
    port=5432,
    database="rutasegura_db",
)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
)


class Base(DeclarativeBase):
    pass
