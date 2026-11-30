
from pathlib import Path
from datetime import datetime, timezone

import joblib
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

# 1. Ubicación de los archivos
BASE_DIR = Path(__file__).resolve().parent.parent

ARCHIVO_DATOS = (
    BASE_DIR / "data" / "processed"
    / "accidentes_puebla_2021_2025.csv"
)

CARPETA_MODELOS = BASE_DIR / "ml" / "models"
CARPETA_MODELOS.mkdir(parents=True, exist_ok=True)

ARCHIVO_MODELO = (
    CARPETA_MODELOS / "modelo_gravedad_final.joblib"
)

# 2. Características que utilizará el modelo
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

print("🚗 Cargando datos de RutaSegura MX...")

# 3. Leer los datos
df = pd.read_csv(
    ARCHIVO_DATOS,
    encoding="utf-8-sig",
    low_memory=False
)

# Entrenamiento con 2021, 2022, 2023 y 2024
train = df[df["ANIO"].between(2021, 2024)].copy()

for columna in CATEGORICAS:
    train[columna] = train[columna].astype(str)

train["ID_HORA"] = pd.to_numeric(
    train["ID_HORA"],
    errors="raise"
)

X_train = train[VARIABLES]
y_train = train["CLASACC"]

print("Registros de entrenamiento:", len(train))
print(
    "Años utilizados:",
    sorted(train["ANIO"].unique())
)

# 4. Preparar las variables
preprocesamiento = ColumnTransformer([
    (
        "categoricas",
        OneHotEncoder(handle_unknown="ignore"),
        CATEGORICAS
    ),
    (
        "numericas",
        StandardScaler(),
        NUMERICAS
    )
])

# 5. Crear Random Forest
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
            n_jobs=-1
        )
    )
])

# 6. Entrenar el modelo
print("\n🧠 Entrenando Random Forest...")
modelo.fit(X_train, y_train)

# 7. Guardar modelo con sus metadatos
paquete = {
    "modelo": modelo,
    "variables": VARIABLES,
    "categoricas": CATEGORICAS,
    "version": "1.0",
    "algoritmo": "RandomForestClassifier",
    "anios_entrenamiento": "2021-2024",
    "fecha_entrenamiento_utc": (
        datetime.now(timezone.utc).isoformat()
    ),
    "limitaciones": (
        "Clasificador experimental de gravedad. "
        "No predice la ocurrencia de accidentes "
        "ni garantiza seguridad vial."
    )
}

joblib.dump(paquete, ARCHIVO_MODELO)

# 8. Comprobar que el archivo funciona
verificacion = joblib.load(ARCHIVO_MODELO)

print("\n✅ Modelo guardado y verificado")
print("Archivo:", ARCHIVO_MODELO)
print("Algoritmo:", verificacion["algoritmo"])
print(
    "Categorías:",
    list(verificacion["modelo"].classes_)
)
print("\n Entrenamiento finalizado.")
