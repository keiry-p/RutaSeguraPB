
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent

archivo = (
    BASE_DIR
    / "data"
    / "processed"
    / "accidentes_puebla_2021_2025.csv"
)

print("🚗 Revisando calidad de datos...")

df = pd.read_csv(
    archivo,
    encoding="utf-8-sig",
    low_memory=False
)

print("\n--- DIMENSIONES ---")
print("Registros:", len(df))
print("Columnas:", len(df.columns))

print("\n--- VALORES FALTANTES ---")
faltantes = df.isnull().sum()
print(faltantes[faltantes > 0].sort_values(ascending=False))

print("\n--- REGISTROS DUPLICADOS ---")
print(df.duplicated().sum())

print("\n--- AÑOS ---")
print(df["ANIO"].value_counts().sort_index())

print("\n--- HORAS FUERA DE RANGO ---")
horas = pd.to_numeric(df["ID_HORA"], errors="coerce")

horas_invalidas = (
    horas.isna() | (horas < 0) | (horas > 23)
)

print("Registros a revisar:", horas_invalidas.sum())
print(
    df.loc[horas_invalidas, "ID_HORA"]
    .value_counts(dropna=False)
    .head(10)
)

print("\n--- MUNICIPIOS ---")
print("Claves municipales diferentes:", df["CVE_MUN"].nunique())

print("\n--- CLASIFICACIÓN DE ACCIDENTES ---")
print(df["CLASACC"].value_counts(dropna=False))

print("\n✅ Revisión terminada.")
