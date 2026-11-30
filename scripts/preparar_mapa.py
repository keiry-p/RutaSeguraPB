
from pathlib import Path

import geopandas as gpd
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent

RUTA_ACCIDENTES = (
    BASE_DIR / "data" / "processed"
    / "accidentes_puebla_2021_2025.csv"
)

RUTA_MAPA = BASE_DIR / "data" / "geo" / "21mun.shp"

RUTA_SALIDA = (
    BASE_DIR / "data" / "geo"
    / "puebla_accidentes_municipios.geojson"
)

print("🗺️ Preparando mapa de RutaSegura PB...")

# 1. Cargar accidentes históricos
accidentes = pd.read_csv(
    RUTA_ACCIDENTES,
    encoding="utf-8-sig",
    low_memory=False
)

# 2. Contar accidentes por municipio
conteos = (
    accidentes.groupby("CVE_MUN")
    .size()
    .reset_index(name="total_accidentes")
)

# 3. Leer límites municipales oficiales
municipios = gpd.read_file(RUTA_MAPA)

# 4. Normalizar las claves municipales
conteos["CVE_MUN"] = (
    pd.to_numeric(conteos["CVE_MUN"])
    .astype(int)
    .astype(str)
    .str.zfill(3)
)

municipios["CVE_MUN"] = (
    municipios["CVE_MUN"]
    .astype(str)
    .str.zfill(3)
)

# 5. Unir la información
mapa = municipios.merge(
    conteos,
    on="CVE_MUN",
    how="left"
)

# Los municipios sin registros no deben confundirse
# con municipios donde se comprobó ausencia de accidentes.
mapa["sin_registros"] = mapa["total_accidentes"].isna()

# 6. Convertir coordenadas para mapas web
mapa = mapa.to_crs(epsg=4326)

# 7. Guardar GeoJSON
mapa.to_file(
    RUTA_SALIDA,
    driver="GeoJSON"
)

print("✅ Mapa preparado correctamente")
print("Municipios en el mapa:", len(mapa))
print(
    "Municipios con registros:",
    int((~mapa["sin_registros"]).sum())
)
print(
    "Municipios sin registros:",
    int(mapa["sin_registros"].sum())
)
print("Archivo:", RUTA_SALIDA)
