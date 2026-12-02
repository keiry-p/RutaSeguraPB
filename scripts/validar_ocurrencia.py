
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import brier_score_loss

BASE = Path(__file__).resolve().parent.parent

RUTA_DATOS = (
    BASE / "data/processed/ocurrencia_intervalos.csv"
)

RUTA_MODELO = (
    BASE / "ml/models/modelo_ocurrencia.joblib"
)

RUTA_REPORTE = (
    BASE / "reports/calibracion_ocurrencia.csv"
)

VARIABLES = [
    "CVE_MUN",
    "MES",
    "dia_semana",
    "ID_HORA",
]

print("Cargando modelo y datos...")

modelo = joblib.load(RUTA_MODELO)
datos = pd.read_csv(RUTA_DATOS)

# Evaluamos exclusivamente el año 2025
datos_2025 = datos[datos["ANIO"] == 2025]

# Contar los días disponibles en 2025
calendario = pd.date_range(
    "2025-01-01",
    "2025-12-31",
    freq="D"
)

dias = pd.DataFrame({
    "MES": calendario.month,
    "dia_semana": calendario.dayofweek,
})

dias = (
    dias.groupby(["MES", "dia_semana"])
    .size()
    .reset_index(name="total")
)

# Todas las combinaciones posibles
combinaciones = pd.MultiIndex.from_product(
    [
        range(1, 218),
        range(1, 13),
        range(7),
        range(24),
    ],
    names=VARIABLES,
).to_frame(index=False)

combinaciones = combinaciones.merge(
    dias,
    on=["MES", "dia_semana"],
    how="left"
)

positivos = (
    datos_2025.groupby(VARIABLES, as_index=False)[
        "intervalos_con_accidente"
    ]
    .sum()
)

evaluacion = combinaciones.merge(
    positivos,
    on=VARIABLES,
    how="left"
)

evaluacion["intervalos_con_accidente"] = (
    evaluacion["intervalos_con_accidente"]
    .fillna(0)
    .astype(int)
)

evaluacion["sin_registro"] = (
    evaluacion["total"]
    - evaluacion["intervalos_con_accidente"]
)

if (evaluacion["sin_registro"] < 0).any():
    raise ValueError(
        "Los intervalos positivos superan los disponibles."
    )

# Probabilidad estimada para cada combinación
evaluacion["probabilidad"] = (
    modelo.predict_proba(
        evaluacion[VARIABLES]
    )[:, 1]
)

# Agrupar estimaciones en intervalos de probabilidad
limites = [0, 0.001, 0.005, 0.01, 0.05, 0.10, 0.20, 0.50, 1.0]

evaluacion["grupo"] = pd.cut(
    evaluacion["probabilidad"],
    bins=limites,
    include_lowest=True
)

evaluacion["probabilidad_ponderada"] = (
    evaluacion["probabilidad"] * evaluacion["total"]
)

reporte = (
    evaluacion.groupby("grupo", observed=True)
    .agg(
        intervalos=("total", "sum"),
        con_accidente=("intervalos_con_accidente", "sum"),
        suma_probabilidades=("probabilidad_ponderada", "sum"),
    )
    .reset_index()
)

reporte = reporte[reporte["intervalos"] > 0].copy()

reporte["estimado_pct"] = (
    reporte["suma_probabilidades"]
    / reporte["intervalos"]
    * 100
)

reporte["observado_pct"] = (
    reporte["con_accidente"]
    / reporte["intervalos"]
    * 100
)

reporte["diferencia_puntos"] = abs(
    reporte["estimado_pct"]
    - reporte["observado_pct"]
)

# Brier calculado con conteos agregados,
# sin generar millones de filas.
errores = (
    evaluacion["intervalos_con_accidente"]
    * (1 - evaluacion["probabilidad"]) ** 2
    +
    evaluacion["sin_registro"]
    * evaluacion["probabilidad"] ** 2
)

brier = errores.sum() / evaluacion["total"].sum()

# Error medio de calibración, ponderado
ece = (
    (
        reporte["diferencia_puntos"]
        * reporte["intervalos"]
    ).sum()
    / reporte["intervalos"].sum()
)

RUTA_REPORTE.parent.mkdir(
    parents=True,
    exist_ok=True
)

reporte.to_csv(RUTA_REPORTE, index=False)

print("\nVALIDACION DE CALIBRACION - 2025")
print("--------------------------------")

print(
    reporte[
        [
            "grupo",
            "intervalos",
            "estimado_pct",
            "observado_pct",
        ]
    ].round(3).to_string(index=False)
)

print(f"\nBrier: {brier:.6f}")
print(f"Error medio de calibracion: {ece:.4f} puntos porcentuales")
print("\nReporte guardado en:", RUTA_REPORTE)

print(
    "\nIMPORTANTE: revisa especialmente los grupos "
    "con pocas observaciones. Estas metricas no "
    "validan por si solas el modelo para alertas viales."
)
