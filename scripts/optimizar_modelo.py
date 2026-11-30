
from pathlib import Path
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

BASE_DIR = Path(__file__).resolve().parent.parent

ARCHIVO = (
    BASE_DIR
    / "data"
    / "processed"
    / "accidentes_puebla_2021_2025.csv"
)

CARPETA_REPORTES = BASE_DIR / "reports"
CARPETA_REPORTES.mkdir(exist_ok=True)

VARIABLES = [
    "CVE_MUN",
    "MES",
    "ID_HORA",
    "DIASEMANA",
    "URBANA",
    "SUBURBANA",
    "TIPACCID",
]

CATEGORICAS = [
    "CVE_MUN",
    "MES",
    "DIASEMANA",
    "URBANA",
    "SUBURBANA",
    "TIPACCID",
]

NUMERICAS = ["ID_HORA"]


def crear_modelo(parametros):
    preprocesamiento = ColumnTransformer([
        (
            "categoricas",
            OneHotEncoder(handle_unknown="ignore"),
            CATEGORICAS,
        ),
        (
            "numericas",
            StandardScaler(),
            NUMERICAS,
        ),
    ])

    clasificador = RandomForestClassifier(
        **parametros,
        class_weight="balanced_subsample",
        random_state=42,
        n_jobs=-1,
    )

    return Pipeline([
        ("preprocesamiento", preprocesamiento),
        ("clasificador", clasificador),
    ])


print("\nCargando datos de Puebla...")

df = pd.read_csv(
    ARCHIVO,
    encoding="utf-8-sig",
    low_memory=False,
)

for columna in CATEGORICAS:
    df[columna] = df[columna].astype(str)

df["ID_HORA"] = pd.to_numeric(
    df["ID_HORA"],
    errors="coerce",
)

df["ANIO"] = pd.to_numeric(
    df["ANIO"],
    errors="coerce",
)

df = df.dropna(
    subset=["ANIO", "CLASACC", "ID_HORA"]
)

print("Registros disponibles:", len(df))

# Validación temporal:
# Nunca entrenamos con años posteriores al año validado.
PLIEGUES = [
    ([2021], 2022),
    ([2021, 2022], 2023),
    ([2021, 2022, 2023], 2024),
]

# Cuatro configuraciones para buscar mejores parámetros.
CONFIGURACIONES = [
    {
        "n_estimators": 80,
        "max_depth": 12,
        "min_samples_leaf": 5,
    },
    {
        "n_estimators": 80,
        "max_depth": 18,
        "min_samples_leaf": 5,
    },
    {
        "n_estimators": 120,
        "max_depth": 12,
        "min_samples_leaf": 3,
    },
    {
        "n_estimators": 120,
        "max_depth": 18,
        "min_samples_leaf": 3,
    },
]

resultados = []

print("\n===== VALIDACIÓN CRUZADA TEMPORAL =====")

for numero, parametros in enumerate(CONFIGURACIONES, start=1):

    print(f"\nConfiguración {numero}/{len(CONFIGURACIONES)}")
    print(parametros)

    metricas = []

    for anios_entrenamiento, anio_validacion in PLIEGUES:

        train = df[df["ANIO"].isin(anios_entrenamiento)]
        valid = df[df["ANIO"] == anio_validacion]

        if train.empty or valid.empty:
            raise ValueError(
                f"Faltan datos para validar el año {anio_validacion}"
            )

        X_train = train[VARIABLES]
        y_train = train["CLASACC"]

        X_valid = valid[VARIABLES]
        y_valid = valid["CLASACC"]

        modelo = crear_modelo(parametros)
        modelo.fit(X_train, y_train)

        predicciones = modelo.predict(X_valid)

        balanceada = balanced_accuracy_score(
            y_valid,
            predicciones,
        )

        f1_macro = f1_score(
            y_valid,
            predicciones,
            average="macro",
            zero_division=0,
        )

        metricas.append({
            "balanced_accuracy": balanceada,
            "f1_macro": f1_macro,
        })

        print(
            f"  Año {anio_validacion}: "
            f"balanced_accuracy={balanceada:.4f}, "
            f"f1_macro={f1_macro:.4f}"
        )

    resultado = {
        "configuracion": numero,
        **parametros,
        "balanced_accuracy_cv": sum(
            m["balanced_accuracy"] for m in metricas
        ) / len(metricas),
        "f1_macro_cv": sum(
            m["f1_macro"] for m in metricas
        ) / len(metricas),
    }

    resultados.append(resultado)

tabla = pd.DataFrame(resultados)

# Selección por balanced accuracy promedio.
tabla = tabla.sort_values(
    ["balanced_accuracy_cv", "f1_macro_cv"],
    ascending=False,
)

tabla.to_csv(
    CARPETA_REPORTES / "optimizacion_modelo.csv",
    index=False,
    encoding="utf-8-sig",
)

print("\n===== RESULTADOS DE OPTIMIZACIÓN =====")
print(tabla.to_string(index=False))

mejor = tabla.iloc[0]

mejores_parametros = {
    "n_estimators": int(mejor["n_estimators"]),
    "max_depth": int(mejor["max_depth"]),
    "min_samples_leaf": int(mejor["min_samples_leaf"]),
}

print("\n===== MEJORES PARÁMETROS =====")
print(mejores_parametros)

# Prueba final independiente.
# El año 2025 NO participó en la optimización.
train_final = df[df["ANIO"].between(2021, 2024)]
test_final = df[df["ANIO"] == 2025]

if train_final.empty or test_final.empty:
    raise ValueError("Faltan datos de entrenamiento o de prueba 2025")

modelo_final = crear_modelo(mejores_parametros)

modelo_final.fit(
    train_final[VARIABLES],
    train_final["CLASACC"],
)

pred_final = modelo_final.predict(
    test_final[VARIABLES]
)

print("\n===== EVALUACIÓN INDEPENDIENTE 2025 =====")

print(
    "Accuracy:",
    round(
        accuracy_score(
            test_final["CLASACC"],
            pred_final,
        ),
        4,
    ),
)

print(
    "Balanced accuracy:",
    round(
        balanced_accuracy_score(
            test_final["CLASACC"],
            pred_final,
        ),
        4,
    ),
)

print(
    "F1 macro:",
    round(
        f1_score(
            test_final["CLASACC"],
            pred_final,
            average="macro",
            zero_division=0,
        ),
        4,
    ),
)

print("\nResultados guardados en reports/optimizacion_modelo.csv")
print("El modelo publicado en AWS NO fue modificado.")
print("\nOPTIMIZACIÓN FINALIZADA")
