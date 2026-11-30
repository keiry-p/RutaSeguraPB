
from pathlib import Path
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
    classification_report
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import (
    OneHotEncoder,
    StandardScaler
)

BASE_DIR = Path(__file__).resolve().parent.parent

archivo = (
    BASE_DIR / "data" / "processed"
    / "accidentes_puebla_2021_2025.csv"
)

df = pd.read_csv(
    archivo,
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
    "TIPACCID"
]

categoricas = [
    "CVE_MUN",
    "MES",
    "DIASEMANA",
    "URBANA",
    "SUBURBANA",
    "TIPACCID"
]

numericas = ["ID_HORA"]

# Convertir claves a categorías
for columna in categoricas:
    df[columna] = df[columna].astype(str)

df["ID_HORA"] = pd.to_numeric(
    df["ID_HORA"], errors="coerce"
)

# Entrenar con 2021-2023 y validar con 2024
train = df[df["ANIO"].between(2021, 2023)]
valid = df[df["ANIO"] == 2024]

X_train = train[variables]
y_train = train["CLASACC"]

X_valid = valid[variables]
y_valid = valid["CLASACC"]

print("Entrenamiento:", len(X_train))
print("Validación:", len(X_valid))

def preparar_variables():
    return ColumnTransformer([
        (
            "categoricas",
            OneHotEncoder(handle_unknown="ignore"),
            categoricas
        ),
        (
            "numericas",
            StandardScaler(),
            numericas
        )
    ])

modelos = {
    "Random Forest": RandomForestClassifier(
        n_estimators=150,
        max_depth=15,
        min_samples_leaf=5,
        class_weight="balanced_subsample",
        random_state=42,
        n_jobs=-1
    ),

    "Regresión Logística": LogisticRegression(
        max_iter=500,
        class_weight="balanced",
        solver="newton-cholesky"
    )
}

resultados = []

for nombre, clasificador in modelos.items():

    print(f"\nEntrenando {nombre}...")

    modelo = Pipeline([
        ("preprocesamiento", preparar_variables()),
        ("clasificador", clasificador)
    ])

    modelo.fit(X_train, y_train)
    pred = modelo.predict(X_valid)

    accuracy = accuracy_score(y_valid, pred)
    balanceada = balanced_accuracy_score(y_valid, pred)
    f1 = f1_score(y_valid, pred, average="macro")

    resultados.append({
        "Modelo": nombre,
        "Accuracy": round(accuracy, 4),
        "Balanceada": round(balanceada, 4),
        "F1 macro": round(f1, 4)
    })

    print(classification_report(
        y_valid,
        pred,
        zero_division=0
    ))

print("\n====== COMPARACIÓN EN 2024 ======")

tabla = pd.DataFrame(resultados)
print(tabla.to_string(index=False))

print("\nValidación finalizada.")
