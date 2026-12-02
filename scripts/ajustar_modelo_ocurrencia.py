
from pathlib import Path
import json

import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    brier_score_loss,
    average_precision_score,
    log_loss,
)

# =====================================
# 1. RUTAS DEL PROYECTO
# =====================================

BASE = Path(__file__).resolve().parent.parent

ARCHIVO = BASE / "data/processed/ocurrencia_intervalos.csv"
MODELO = BASE / "ml/models/modelo_ocurrencia.joblib"
REPORTE = BASE / "reports/evaluacion_ocurrencia.json"

VARIABLES = [
    "CVE_MUN",
    "MES",
    "dia_semana",
    "ID_HORA",
]

print("Cargando datos históricos...")

datos = pd.read_csv(ARCHIVO)

# =====================================
# 2. PREPARAR INTERVALOS
# =====================================

def preparar_periodo(inicio, fin):

    calendario = pd.date_range(
        inicio,
        fin,
        freq="D"
    )

    fechas = pd.DataFrame({
        "MES": calendario.month,
        "dia_semana": calendario.dayofweek,
    })

    # Número de días existentes para cada
    # combinación de mes y día de semana
    dias = (
        fechas.groupby(["MES", "dia_semana"])
        .size()
        .reset_index(name="intervalos_totales")
    )

    # Todas las combinaciones posibles:
    # 217 municipios, 12 meses,
    # 7 días y 24 horas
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
        how="left",
    )

    anio_inicio = pd.Timestamp(inicio).year
    anio_fin = pd.Timestamp(fin).year

    historicos = datos[
        datos["ANIO"].between(
            anio_inicio,
            anio_fin
        )
    ]

    positivos = (
        historicos.groupby(
            VARIABLES,
            as_index=False
        )["intervalos_con_accidente"]
        .sum()
    )

    resultado = combinaciones.merge(
        positivos,
        on=VARIABLES,
        how="left",
    )

    resultado["intervalos_con_accidente"] = (
        resultado["intervalos_con_accidente"]
        .fillna(0)
        .astype(int)
    )

    # Intervalos sin accidente registrado
    resultado["intervalos_sin_registro"] = (
        resultado["intervalos_totales"]
        - resultado["intervalos_con_accidente"]
    )

    if (
        resultado["intervalos_sin_registro"] < 0
    ).any():
        raise ValueError(
            "Los conteos superan los días disponibles."
        )

    return resultado


# =====================================
# 3. SEPARAR ENTRENAMIENTO Y PRUEBA
# =====================================

print("Preparando entrenamiento 2021-2024...")

entrenamiento = preparar_periodo(
    "2021-01-01",
    "2024-12-31"
)

print("Preparando evaluación 2025...")

prueba = preparar_periodo(
    "2025-01-01",
    "2025-12-31"
)

# =====================================
# 4. CONSTRUIR EJEMPLOS
# =====================================

def crear_ejemplos(tabla):

    # Intervalos donde se registró
    # al menos un accidente
    positivos = tabla[
        tabla["intervalos_con_accidente"] > 0
    ][
        VARIABLES + ["intervalos_con_accidente"]
    ].copy()

    positivos["objetivo"] = 1
    positivos["peso"] = (
        positivos["intervalos_con_accidente"]
    )

    # Intervalos sin accidente registrado
    negativos = tabla[
        tabla["intervalos_sin_registro"] > 0
    ][
        VARIABLES + ["intervalos_sin_registro"]
    ].copy()

    negativos["objetivo"] = 0
    negativos["peso"] = (
        negativos["intervalos_sin_registro"]
    )

    columnas = VARIABLES + [
        "objetivo",
        "peso"
    ]

    return pd.concat(
        [
            positivos[columnas],
            negativos[columnas]
        ],
        ignore_index=True
    )


train = crear_ejemplos(entrenamiento)
test = crear_ejemplos(prueba)

# =====================================
# 5. CREAR MODELO MACHINE LEARNING
# =====================================

preprocesador = ColumnTransformer([
    (
        "categorias",
        OneHotEncoder(
            handle_unknown="ignore"
        ),
        VARIABLES
    )
])

modelo = Pipeline([
    (
        "preprocesador",
        preprocesador
    ),
    (
        "clasificador",
        LogisticRegression(
            max_iter=350
        )
    )
])

# =====================================
# 6. ENTRENAR MODELO
# =====================================

print("\nEntrenando segundo modelo...")

modelo.fit(
    train[VARIABLES],
    train["objetivo"],
    clasificador__sample_weight=train["peso"]
)

print("Entrenamiento terminado.")

# =====================================
# 7. EVALUAR CON DATOS DE 2025
# =====================================

probabilidades = modelo.predict_proba(
    test[VARIABLES]
)[:, 1]

tasa_base = (
    entrenamiento["intervalos_con_accidente"].sum()
    / entrenamiento["intervalos_totales"].sum()
)

brier_modelo = brier_score_loss(
    test["objetivo"],
    probabilidades,
    sample_weight=test["peso"]
)

brier_referencia = brier_score_loss(
    test["objetivo"],
    np.full(len(test), tasa_base),
    sample_weight=test["peso"]
)

pr_auc = average_precision_score(
    test["objetivo"],
    probabilidades,
    sample_weight=test["peso"]
)

perdida_log = log_loss(
    test["objetivo"],
    probabilidades,
    sample_weight=test["peso"],
    labels=[0, 1]
)

# =====================================
# 8. GUARDAR MODELO Y RESULTADOS
# =====================================

MODELO.parent.mkdir(
    parents=True,
    exist_ok=True
)

REPORTE.parent.mkdir(
    parents=True,
    exist_ok=True
)

joblib.dump(modelo, MODELO)

reporte = {
    "modelo": "Regresion logistica",
    "entrenamiento": "2021-2024",
    "evaluacion": "2025",
    "tasa_base_entrenamiento": float(tasa_base),
    "brier_modelo": float(brier_modelo),
    "brier_referencia": float(brier_referencia),
    "pr_auc": float(pr_auc),
    "log_loss": float(perdida_log)
}

REPORTE.write_text(
    json.dumps(
        reporte,
        indent=2,
        ensure_ascii=False
    ),
    encoding="utf-8"
)

# =====================================
# 9. MOSTRAR RESULTADOS
# =====================================

print("\n================================")
print("MODELO DE OCURRENCIA ENTRENADO")
print("================================")

print("Entrenamiento: 2021-2024")
print("Evaluación: 2025")

print(
    f"Tasa base: {tasa_base:.4%}"
)

print(
    f"Brier modelo: {brier_modelo:.6f}"
)

print(
    f"Brier referencia: {brier_referencia:.6f}"
)

print(
    f"PR-AUC: {pr_auc:.6f}"
)

print(
    f"Log loss: {perdida_log:.6f}"
)

print("\nModelo guardado en:")
print(MODELO)

print("\nReporte guardado en:")
print(REPORTE)

if brier_modelo < brier_referencia:
    print(
        "\nEl modelo supera la referencia "
        "en la métrica Brier."
    )
else:
    print(
        "\nATENCIÓN: el modelo no supera "
        "la referencia."
    )
    print(
        "No publicar probabilidades todavía."
    )

print(
    "\nIMPORTANTE: estas estimaciones "
    "se refieren a accidentes registrados, "
    "no a accidentes en tiempo real."
)
