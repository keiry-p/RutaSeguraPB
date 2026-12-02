
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent.parent

DATOS = BASE / "data/processed/ocurrencia_intervalos.csv"
MODELO = BASE / "ml/models/modelo_ocurrencia.joblib"
REPORTE = BASE / "reports/validacion_municipios_ocurrencia.csv"

VARIABLES = ["CVE_MUN", "MES", "dia_semana", "ID_HORA"]

print("Cargando modelo y registros de 2025...")

modelo = joblib.load(MODELO)
datos = pd.read_csv(DATOS)

# Solo usamos 2025 para evaluar.
datos = datos[datos["ANIO"] == 2025]

# Construir calendario completo de 2025.
calendario = pd.date_range(
    "2025-01-01", "2025-12-31", freq="D"
)

dias = pd.DataFrame({
    "MES": calendario.month,
    "dia_semana": calendario.dayofweek,
})

dias = (
    dias.groupby(["MES", "dia_semana"])
    .size()
    .reset_index(name="intervalos")
)

# Incluir todos los municipios, meses, días y horas.
combinaciones = pd.MultiIndex.from_product(
    [range(1, 218), range(1, 13), range(7), range(24)],
    names=VARIABLES
).to_frame(index=False)

tabla = combinaciones.merge(
    dias,
    on=["MES", "dia_semana"],
    how="left"
)

# Intervalos con al menos un accidente registrado.
positivos = (
    datos.groupby(VARIABLES, as_index=False)[
        "intervalos_con_accidente"
    ].sum()
)

tabla = tabla.merge(
    positivos,
    on=VARIABLES,
    how="left"
)

tabla["intervalos_con_accidente"] = (
    tabla["intervalos_con_accidente"]
    .fillna(0)
    .astype(int)
)

if (
    tabla["intervalos_con_accidente"] > tabla["intervalos"]
).any():
    raise ValueError("Hay conteos superiores a los intervalos.")

# Calcular estimaciones del modelo.
print("Calculando estimaciones por municipio...")

tabla["probabilidad"] = modelo.predict_proba(
    tabla[VARIABLES]
)[:, 1]

# Número esperado de intervalos con registro,
# según las probabilidades del modelo.
tabla["esperados"] = (
    tabla["probabilidad"] * tabla["intervalos"]
)

# Brier por municipio, sin crear millones de filas.
tabla["error_brier"] = (
    tabla["intervalos_con_accidente"]
    * (1 - tabla["probabilidad"]) ** 2
    + (
        tabla["intervalos"]
        - tabla["intervalos_con_accidente"]
    ) * tabla["probabilidad"] ** 2
)

reporte = (
    tabla.groupby("CVE_MUN")
    .agg(
        intervalos=("intervalos", "sum"),
        observados=("intervalos_con_accidente", "sum"),
        esperados=("esperados", "sum"),
        suma_error=("error_brier", "sum"),
    )
    .reset_index()
)

reporte["observado_pct"] = (
    100 * reporte["observados"] / reporte["intervalos"]
)

reporte["estimado_pct"] = (
    100 * reporte["esperados"] / reporte["intervalos"]
)

reporte["diferencia_pp"] = (
    reporte["estimado_pct"] - reporte["observado_pct"]
)

reporte["brier"] = (
    reporte["suma_error"] / reporte["intervalos"]
)

REPORTE.parent.mkdir(parents=True, exist_ok=True)
reporte.to_csv(REPORTE, index=False)

print("\nVALIDACION POR MUNICIPIO - 2025")
print("--------------------------------")

# Mostrar municipios que hemos consultado.
municipios_ejemplo = [114, 19, 3]

muestra = reporte[
    reporte["CVE_MUN"].isin(municipios_ejemplo)
]

print(
    muestra[
        [
            "CVE_MUN",
            "observados",
            "esperados",
            "observado_pct",
            "estimado_pct",
            "diferencia_pp",
        ]
    ].round(3).to_string(index=False)
)

print("\nMunicipios evaluados:", len(reporte))
print("Reporte guardado en:", REPORTE)

print(
    "\nAVISO: la validacion corresponde a "
    "accidentes registrados, no al riesgo "
    "de conducir por una ruta especifica."
)
