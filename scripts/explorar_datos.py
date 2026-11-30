
from pathlib import Path
import pandas as pd

# Ruta principal del proyecto
BASE_DIR = Path(__file__).resolve().parent.parent

# Carpeta donde guardamos los CSV originales
DATA_DIR = BASE_DIR / "data" / "raw"

# Archivos que queremos analizar
archivos = [
    f"atus_anual_{anio}.csv"
    for anio in range(2021, 2026)
]

for archivo in archivos:
    ruta = DATA_DIR / archivo

    print("\n" + "=" * 55)
    print(f"ANALIZANDO: {archivo}")
    print("=" * 55)

    if not ruta.exists():
        print("ERROR: No se encontró el archivo.")
        continue

    try:
        # Leemos únicamente las primeras 5 filas
        df = pd.read_csv(
            ruta,
            nrows=5,
            encoding="utf-8-sig"
        )

        print("\nColumnas:")
        print(df.columns.tolist())

        print("\nPrimeros registros:")
        print(df.head(3).to_string(index=False))

        print("\nTipos de datos:")
        print(df.dtypes.to_string())

    except Exception as error:
        print(f"Error al leer el archivo: {error}")