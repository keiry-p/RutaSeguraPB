
from pathlib import Path
from functools import lru_cache

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
import joblib
from pydantic import BaseModel, Field
from sqlalchemy.exc import SQLAlchemyError
from backend.database import SessionLocal
from backend.models import Prediccion

app = FastAPI(
    title="RutaSegura MX",
    description="API de análisis de accidentes viales en Puebla",
    version="1.0.0"
)

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_PATH = (
    BASE_DIR
    / "data"
    / "processed"
    / "accidentes_puebla_2021_2025.csv"
)

DIAS = [
    "Lunes",
    "Martes",
    "Miércoles",
    "Jueves",
    "Viernes",
    "Sábado",
    "Domingo"
]


# Cargar datos una sola vez y reutilizarlos
@lru_cache(maxsize=1)
def cargar_datos():
    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"No se encontró el archivo: {DATA_PATH}"
        )

    df = pd.read_csv(
        DATA_PATH,
        encoding="utf-8-sig",
        low_memory=False
    )

    return df


# Ruta principal
@app.get("/")
def inicio():
    return {
        "proyecto": "RutaSegura MX",
        "mensaje": "API funcionando correctamente",
        "estado": "En desarrollo"
    }


# Comprobar conexión
@app.get("/salud")
def verificar_salud():
    return {
        "status": "ok",
        "servicio": "RutaSegura MX API"
    }


# Obtener municipios disponibles
@app.get("/municipios")
def obtener_municipios():
    df = cargar_datos()

    claves = sorted(
        int(clave)
        for clave in df["CVE_MUN"].dropna().unique()
    )

    return {
        "municipios": claves
    }


# Consultar accidentes por municipio, día y hora
@app.get("/analisis")
def analizar_accidentes(
    municipio: int = Query(..., ge=1, le=999),
    dia: str = Query(...),
    hora: int = Query(..., ge=0, le=23)
):
    if dia not in DIAS:
        raise HTTPException(
            status_code=422,
            detail="Día de la semana no válido"
        )

    df = cargar_datos()

    filtrados = df[
        (df["CVE_MUN"] == municipio)
        & (df["DIASEMANA"] == dia)
        & (df["ID_HORA"] == hora)
    ]

    clasificacion = {
        str(clave): int(valor)
        for clave, valor in (
            filtrados["CLASACC"]
            .value_counts()
            .items()
        )
    }

    tipos = {
        str(clave): int(valor)
        for clave, valor in (
            filtrados["TIPACCID"]
            .value_counts()
            .head(5)
            .items()
        )
    }

    return {
        "municipio": municipio,
        "dia": dia,
        "hora": hora,
        "periodo": "2021-2025",
        "total_accidentes": int(len(filtrados)),
        "clasificacion": clasificacion,
        "tipos_accidente": tipos,
        "tipo_resultado": "Análisis histórico"
    }

# ==========================================
# MACHINE LEARNING - RUTASEGURA MX
# ==========================================

RUTA_MODELO = (
    BASE_DIR / "ml" / "models"
    / "modelo_gravedad_final.joblib"
)


# Cargar el modelo entrenado una sola vez
@lru_cache(maxsize=1)
def cargar_modelo():
    # Solo cargar archivos generados por nuestro proyecto.
    # Los archivos joblib de fuentes desconocidas no son seguros.
    paquete = joblib.load(RUTA_MODELO)
    return paquete


# Datos que recibirá nuestra API
class DatosAccidente(BaseModel):
    CVE_MUN: int = Field(ge=1, le=999)
    MES: int = Field(ge=1, le=12)
    ID_HORA: int = Field(ge=0, le=23)
    DIASEMANA: str
    URBANA: str
    SUBURBANA: str
    TIPACCID: str


# Endpoint para clasificar gravedad
@app.post("/predecir")
def predecir_gravedad(datos: DatosAccidente):

    # Validar el día de la semana
    if datos.DIASEMANA not in DIAS:
        raise HTTPException(
            status_code=422,
            detail="Día de la semana no válido"
        )

    try:
        paquete = cargar_modelo()
    except (FileNotFoundError, OSError):
        raise HTTPException(
            status_code=503,
            detail="Modelo no disponible"
        )

    modelo = paquete["modelo"]

    # Convertir datos al formato del entrenamiento
    entrada = pd.DataFrame([{
        "CVE_MUN": str(datos.CVE_MUN),
        "MES": str(datos.MES),
        "ID_HORA": datos.ID_HORA,
        "DIASEMANA": datos.DIASEMANA,
        "URBANA": datos.URBANA,
        "SUBURBANA": datos.SUBURBANA,
        "TIPACCID": datos.TIPACCID
    }])

    # El modelo realiza la clasificación
    prediccion = modelo.predict(entrada)[0]


    # Guardar el resultado en PostgreSQL
    db = SessionLocal()

    try:
        registro = Prediccion(
            municipio=datos.CVE_MUN,
            mes=datos.MES,
            hora=datos.ID_HORA,
            dia_semana=datos.DIASEMANA,
            zona_urbana=datos.URBANA,
            zona_suburbana=datos.SUBURBANA,
            tipo_accidente=datos.TIPACCID,
            clasificacion_estimada=str(prediccion),
            modelo="Random Forest"
        )

        db.add(registro)
        db.commit()
        db.refresh(registro)

        id_prediccion = registro.id

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="No se pudo guardar la predicción en PostgreSQL"
        )

    finally:
        db.close()

    return {
         "id_prediccion": id_prediccion,
        "clasificacion_estimada": str(prediccion),
        "modelo": "Random Forest",
        "version": paquete["version"],
        "tipo_resultado": "Predicción experimental",
        "advertencia": (
            "Esta clasificación estima la gravedad "
            "de un accidente hipotético con características "
            "conocidas. No predice si ocurrirá un accidente "
            "ni debe utilizarse como alerta de seguridad."
        )
    }


# ==========================================
# HISTORIAL DE PREDICCIONES
# ==========================================

@app.get("/historial")
def obtener_historial():
    db = SessionLocal()

    try:
        registros = (
            db.query(Prediccion)
            .order_by(Prediccion.id.desc())
            .limit(20)
            .all()
        )

        historial = []

        for registro in registros:
            historial.append({
                "id": registro.id,
                "municipio": registro.municipio,
                "mes": registro.mes,
                "dia_semana": registro.dia_semana,
                "hora": registro.hora,
                "tipo_accidente": registro.tipo_accidente,
                "clasificacion_estimada": (
                    registro.clasificacion_estimada
                ),
                "modelo": registro.modelo,
                "fecha_consulta": (
                    registro.fecha_consulta.isoformat()
                    if registro.fecha_consulta else None
                )
            })

        return {
            "total_mostrado": len(historial),
            "predicciones": historial
        }

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="No se pudo consultar el historial"
        )

    finally:
        db.close()


