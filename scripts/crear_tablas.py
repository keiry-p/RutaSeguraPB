
from pathlib import Path
import sys

from sqlalchemy import inspect

# Ubicar la carpeta principal RutaSeguraMX
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from backend.database import Base, engine
from backend.models import Prediccion

print("🐘 Conectando con PostgreSQL...")

# Crear las tablas definidas si todavía no existen
Base.metadata.create_all(bind=engine)

# Comprobar las tablas existentes
inspector = inspect(engine)
tablas = inspector.get_table_names()

print("\nTablas encontradas:", tablas)

if "predicciones" in tablas:
    print("\n✅ Tabla 'predicciones' creada o verificada")
    print("Base de datos: rutasegura_db")
    print("¡PostgreSQL listo para guardar predicciones!")
else:
    print("\n❌ No se encontró la tabla 'predicciones'")
