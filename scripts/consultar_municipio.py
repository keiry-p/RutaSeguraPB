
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

# Parámetros de la consulta
municipio = 114
dia = "Viernes"
hora = 18

# Filtrar los registros
resultado = df[
    (df["CVE_MUN"] == municipio)
    & (df["DIASEMANA"] == dia)
    & (df["ID_HORA"] == hora)
].copy()

print("RUTASEGURA MX - CONSULTA MUNICIPAL")
print("=" * 45)

print("Clave del municipio:", municipio)
print("Día:", dia)
print("Horario:", f"{hora}:00 a {hora}:59")

print("\nAccidentes registrados:", len(resultado))

print("\nClasificación:")
print(resultado["CLASACC"].value_counts())

print("\nTipos de accidente:")
print(resultado["TIPACCID"].value_counts().head(5))
