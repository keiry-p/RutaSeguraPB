
from pathlib import Path
import pandas as pd

# Archivos del proyecto
ORIGEN = Path("data/processed/accidentes_puebla_2021_2025.csv")
DESTINO = Path("data/processed/ocurrencia_intervalos.csv")

# Leer solo las columnas necesarias
columnas = ["CVE_MUN", "ANIO", "MES", "ID_DIA", "ID_HORA"]

df = pd.read_csv(ORIGEN, usecols=columnas)

# Construir la fecha real del accidente
df["fecha"] = pd.to_datetime(
    dict(
        year=df["ANIO"],
        month=df["MES"],
        day=df["ID_DIA"]
    ),
    errors="coerce"
)

# Conservar registros con fecha, municipio y hora válidos
df = df.dropna(subset=["fecha", "CVE_MUN", "ID_HORA"])
df = df[
    df["CVE_MUN"].between(1, 217)
    & df["ID_HORA"].between(0, 23)
].copy()

df["dia_semana"] = df["fecha"].dt.dayofweek

# Contar accidentes por municipio, fecha y hora
conteos = (
    df.groupby(
        ["CVE_MUN", "fecha", "ID_HORA"]
    )
    .size()
    .reset_index(name="accidentes")
)

# Agregar el mes y día de la semana
conteos["ANIO"] = conteos["fecha"].dt.year
conteos["MES"] = conteos["fecha"].dt.month
conteos["dia_semana"] = conteos["fecha"].dt.dayofweek

# Resumir los accidentes por año, municipio,
# mes, día de la semana y hora.
resumen = (
    conteos.groupby(
        ["ANIO", "CVE_MUN", "MES", "dia_semana", "ID_HORA"]
    )
    .agg(
        intervalos_con_accidente=("fecha", "nunique"),
        accidentes=("accidentes", "sum")
    )
    .reset_index()
)

DESTINO.parent.mkdir(parents=True, exist_ok=True)
resumen.to_csv(DESTINO, index=False)

print("DATOS PREPARADOS CORRECTAMENTE")
print("Registros originales:", len(df))
print("Combinaciones con accidentes:", len(resumen))
print("Archivo creado:", DESTINO)
