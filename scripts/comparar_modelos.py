
from pathlib import Path

import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


BASE_DIR = Path(__file__).resolve().parent.parent

ARCHIVO = (
    BASE_DIR / "data" / "processed"
    / "accidentes_puebla_2021_2025.csv"
)

print("Cargando datos...")

df = pd.read_csv(
    ARCHIVO,
    encoding="utf-8-sig",
    low_memory=False
)

variables = [
    "CVE_MUN",
    "MES",
    "ID_HORA",
    "DIASEMANA",
    "URBANA",
    "SUBURBANA",
    "TIPACCID",
]

objetivo = "CLASACC"

categoricas = [
    "CVE_MUN",
    "MES",
    "DIASEMANA",
    "URBANA",
    "SUBURBANA",
    "TIPACCID",
]

for columna in categoricas:
    df[columna] = df[columna].astype(str)

df["ID_HORA"] = pd.to_numeric(
    df["ID_HORA"],
    errors="coerce"
)

# Mantenemos exactamente la misma separación temporal.
entrenamiento = df[df["ANIO"] < 2025]
prueba = df[df["ANIO"] == 2025]

X_train = entrenamiento[variables]
y_train = entrenamiento[objetivo]

X_test = prueba[variables]
y_test = prueba[objetivo]

preprocesamiento = ColumnTransformer(
    transformers=[
        (
            "categoricas",
            OneHotEncoder(handle_unknown="ignore"),
            categoricas,
        ),
        (
            "hora",
            "passthrough",
            ["ID_HORA"],
        ),
    ]
)

modelo = Pipeline([
    ("preprocesamiento", preprocesamiento),
    (
        "clasificador",
        LogisticRegression(
            max_iter=1000,
            class_weight="balanced",
            solver="lbfgs"
        )
    ),
])

print("\nEntrenando Regresión Logística...")
modelo.fit(X_train, y_train)

predicciones = modelo.predict(X_test)

print("\n====== REGRESIÓN LOGÍSTICA ======")

print(
    "Exactitud:",
    round(accuracy_score(y_test, predicciones), 4)
)

print(
    "Exactitud balanceada:",
    round(
        balanced_accuracy_score(y_test, predicciones),
        4
    )
)

print(
    "F1 macro:",
    round(f1_score(y_test, predicciones, average="macro"), 4)
)

print("\nReporte por clasificación:")
print(
    classification_report(
        y_test,
        predicciones,
        zero_division=0
    )
)

etiquetas = ["Sólo daños", "No fatal", "Fatal"]

print("\nMatriz de confusión:")
print(
    pd.DataFrame(
        confusion_matrix(
            y_test,
            predicciones,
            labels=etiquetas
        ),
        index=etiquetas,
        columns=etiquetas,
    )
)

print("\nComparación terminada.")
