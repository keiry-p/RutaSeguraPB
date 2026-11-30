
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent

archivo = (
    BASE_DIR
    / "data"
    / "processed"
    / "accidentes_puebla_2021_2025.csv"
)

df = pd.read_csv(
    archivo,
    encoding="utf-8-sig",
    low_memory=False
)

columnas = [
    "CVE_ENT",
    "CVE_MUN",
    "ANIO",
    "MES",
    "ID_DIA",
    "ID_HORA",
    "ID_MINUTO",
    "DIASEMANA",
    "URBANA",
    "SUBURBANA",
    "CLASACC"
]

for columna in columnas:
    print("\n" + "=" * 45)
    print("COLUMNA:", columna)
    print("=" * 45)

    if columna not in df.columns:
        print("No existe en el archivo")
        continue

    print("Valores diferentes:", df[columna].nunique())

    if columna in ["ID_HORA", "ID_MINUTO", "ID_DIA", "MES"]:
        print("Valores únicos:")
        print(sorted(df[columna].dropna().unique().tolist()))
    else:
        print("Valores más frecuentes:")
        print(df[columna].value_counts(dropna=False).head(15))
