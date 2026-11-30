from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

datos_puebla = []

for anio in range(2021, 2026):
    archivo = RAW_DIR / f"atus_anual_{anio}.csv"

    print(f"\nProcesando año {anio}...")

    # Leer únicamente las columnas necesarias
    df = pd.read_csv(
        archivo,
        encoding="utf-8-sig",
        low_memory=False
    )

    # Filtrar registros del estado de Puebla
    df_puebla = df[
        pd.to_numeric(
            df["CVE_ENT"],
            errors="coerce"
        ) == 21
    ].copy()

    print(f"Accidentes de Puebla en {anio}: {len(df_puebla)}")

    datos_puebla.append(df_puebla)

# Unir los cinco años
df_final = pd.concat(
    datos_puebla,
    ignore_index=True
)

# Guardar resultado
salida = PROCESSED_DIR / "accidentes_puebla_2021_2025.csv"

df_final.to_csv(
    salida,
    index=False,
    encoding="utf-8-sig"
)

print("\n¡Datos unidos correctamente!")
print("Total de registros:", len(df_final))
print("Archivo:", salida)
