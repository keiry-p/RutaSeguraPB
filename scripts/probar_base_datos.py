
from sqlalchemy import text

from pathlib import Path
import sys

# Permitir importar el módulo backend
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from backend.database import engine

print("🐘 Probando conexión con PostgreSQL...")

try:
    with engine.connect() as conexion:
        resultado = conexion.execute(
            text("SELECT current_database(), current_user")
        ).one()

        print("✅ Conexión exitosa")
        print("Base de datos:", resultado[0])
        print("Usuario:", resultado[1])

except Exception as error:
    print("❌ No se pudo conectar")
    print("Tipo de error:", type(error).__name__)
    print(
        "Revisa que PostgreSQL esté encendido "
        "y que la contraseña del archivo .env sea correcta."
    )
