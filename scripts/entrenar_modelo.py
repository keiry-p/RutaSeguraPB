
from pathlib import Path

import joblib
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


# 1. Rutas del proyecto
BASE_DIR = Path(__file__).resolve().parent.parent

ARCHIVO = (
    BASE_DIR / "data" / "processed"
    / "accidentes_puebla_2021_2025.csv"
)

CARPETA_MODELOS = BASE_DIR / "ml" / "models"
CARPETA_MODELOS.mkdir(parents=True, exist_ok=True)


# 2. Cargar datos
print("Cargando datos de RutaSegura MX...")

df = pd.read_csv(
    ARCHIVO,
    encoding="utf-8-sig",
    low_memory=False
)

# Variables disponibles para describir el accidente.
# No usamos muertos ni heridos como predictores.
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

columnas_necesarias = variables + [objetivo, "ANIO"]
df = df[columnas_necesarias].copy()

# Municipio y mes son categorías, no cantidades continuas.
categoricas = [
    "CVE_MUN",
    "MES",
    "DIASEMANA",
    "URBANA",
    "SUBURBANA",
    "TIPACCID",
]

numericas = ["ID_HORA"]

for columna in categoricas:
    df[columna] = df[columna].astype(str)

df["ID_HORA"] = pd.to_numeric(
    df["ID_HORA"],
    errors="coerce"
)


# 3. Separación temporal
entrenamiento = df[df["ANIO"] < 2025].copy()
prueba = df[df["ANIO"] == 2025].copy()

X_train = entrenamiento[variables]
y_train = entrenamiento[objetivo]

X_test = prueba[variables]
y_test = prueba[objetivo]

print("\nRegistros de entrenamiento:", len(X_train))
print("Registros de prueba:", len(X_test))


# 4. Preparar las variables
preprocesamiento = ColumnTransformer(
    transformers=[
        (
            "categoricas",
            Pipeline([
                (
                    "imputar",
                    SimpleImputer(strategy="most_frequent")
                ),
                (
                    "codificar",
                    OneHotEncoder(
                        handle_unknown="ignore"
                    )
                ),
            ]),
            categoricas,
        ),
        (
            "numericas",
            SimpleImputer(strategy="median"),
            numericas,
        ),
    ]
)


# 5. Modelo de referencia
print("\nEvaluando modelo de referencia...")

referencia = DummyClassifier(strategy="most_frequent")
referencia.fit(X_train, y_train)

pred_ref = referencia.predict(X_test)

print(
    "F1 macro de referencia:",
    round(f1_score(y_test, pred_ref, average="macro"), 4)
)


# 6. Entrenar Random Forest
print("\nEntrenando Random Forest...")

modelo = Pipeline([
    ("preprocesamiento", preprocesamiento),
    (
        "clasificador",
        RandomForestClassifier(
            n_estimators=150,
            max_depth=15,
            min_samples_leaf=5,
            class_weight="balanced_subsample",
            random_state=42,
            n_jobs=-1,
        ),
    ),
])

modelo.fit(X_train, y_train)


# 7. Evaluar con datos de 2025
predicciones = modelo.predict(X_test)

print("\n========== RESULTADOS ==========")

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


# 8. Guardar modelo entrenado
ruta_modelo = CARPETA_MODELOS / "modelo_gravedad.joblib"

joblib.dump(modelo, ruta_modelo)

print("\nModelo guardado en:")
print(ruta_modelo)

print("\nEntrenamiento finalizado.")
