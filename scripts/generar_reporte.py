
from pathlib import Path
import json

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent

ARCHIVO = (
    BASE_DIR / "data" / "processed"
    / "accidentes_puebla_2021_2025.csv"
)

CARPETA_REPORTES = BASE_DIR / "reports"
CARPETA_REPORTES.mkdir(exist_ok=True)

print("📊 Generando reporte de RutaSegura MX...")

df = pd.read_csv(
    ARCHIVO,
    encoding="utf-8-sig",
    low_memory=False
)

reporte = {
    "proyecto": "RutaSegura MX",
    "estado": "Puebla",
    "fuente": "INEGI - ATUS",
    "periodo": "2021-2025",
    "total_registros": int(len(df)),
    "total_columnas": int(len(df.columns)),
    "municipios_con_registros": int(
        df["CVE_MUN"].nunique()
    ),
    "registros_por_anio": {
        str(anio): int(total)
        for anio, total in (
            df["ANIO"].value_counts()
            .sort_index()
            .items()
        )
    },
    "clasificacion_accidentes": {
        str(clase): int(total)
        for clase, total in (
            df["CLASACC"].value_counts().items()
        )
    },
    "modelo_seleccionado": "Random Forest",
    "validacion_2024": {
        "accuracy": 0.7681,
        "balanced_accuracy": 0.6704,
        "f1_macro": 0.4993
    },
    "modelo_comparacion": {
        "nombre": "Regresión Logística",
        "accuracy": 0.7397,
        "balanced_accuracy": 0.6677,
        "f1_macro": 0.4763
    },
    "limitaciones": [
        "Los registros no contienen coordenadas exactas de los accidentes.",
        "El modelo clasifica la gravedad de accidentes hipotéticos.",
        "No predice la ocurrencia de accidentes.",
        "La precisión para la categoría Fatal es baja."
    ]
}

SALIDA = CARPETA_REPORTES / "reporte_rutasegura.json"

with open(SALIDA, "w", encoding="utf-8") as archivo:
    json.dump(
        reporte,
        archivo,
        ensure_ascii=False,
        indent=4
    )

print("✅ Reporte generado correctamente")
print("Archivo:", SALIDA)
print("Registros:", reporte["total_registros"])
print("Municipios:", reporte["municipios_con_registros"])
