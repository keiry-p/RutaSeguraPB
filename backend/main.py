
from pathlib import Path
from functools import lru_cache

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
import joblib
from pydantic import BaseModel, Field
from sqlalchemy.exc import SQLAlchemyError
from backend.database import SessionLocal
from backend.models import Prediccion
#se definio las rutas de FastApi y la integracion con el modelo
app = FastAPI(
    title="RutaSegura MX",
    description="API de anÃ¡lisis de accidentes viales en Puebla",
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
    "MiÃ©rcoles",
    "Jueves",
    "Viernes",
    "SÃ¡bado",
    "Domingo"
]


# Cargar datos una sola vez y reutilizarlos
@lru_cache(maxsize=1)
def cargar_datos():
    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"No se encontrÃ³ el archivo: {DATA_PATH}"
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


# Comprobar conexiÃ³n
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


# Consultar accidentes por municipio, dÃ­a y hora
@app.get("/analisis")
def analizar_accidentes(
    municipio: int = Query(..., ge=1, le=999),
    dia: str = Query(...),
    hora: int = Query(..., ge=0, le=23)
):
    if dia not in DIAS:
        raise HTTPException(
            status_code=422,
            detail="DÃ­a de la semana no vÃ¡lido"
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
        "tipo_resultado": "AnÃ¡lisis histÃ³rico"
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

    paquete = joblib.load(RUTA_MODELO)
    return paquete


# Datos que recibirÃ¡ nuestra API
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

    # Validar el dÃ­a de la semana
    if datos.DIASEMANA not in DIAS:
        raise HTTPException(
            status_code=422,
            detail="DÃ­a de la semana no vÃ¡lido"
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

    # El modelo realiza la clasificaciÃ³n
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
            detail="No se pudo guardar la predicciÃ³n en PostgreSQL"
        )

    finally:
        db.close()

    return {
         "id_prediccion": id_prediccion,
        "clasificacion_estimada": str(prediccion),
        "modelo": "Random Forest",
        "version": paquete["version"],
        "tipo_resultado": "PredicciÃ³n experimental",
        "advertencia": (
            "Esta clasificaciÃ³n estima la gravedad "
            "de un accidente hipotÃ©tico con caracterÃ­sticas "
            "conocidas. No predice si ocurrirÃ¡ un accidente "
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


# ==========================================
# PREDICCION DE OCURRENCIA DE ACCIDENTES
# ==========================================

from datetime import date

RUTA_MODELO_OCURRENCIA = (
    BASE_DIR / "ml" / "models"
    / "modelo_ocurrencia.joblib"
)

RUTA_FRECUENCIA = (
    BASE_DIR / "data" / "processed"
    / "ocurrencia_intervalos.csv"
)


# Cargar el segundo modelo una sola vez
@lru_cache(maxsize=1)
def cargar_modelo_ocurrencia():
    return joblib.load(RUTA_MODELO_OCURRENCIA)


# Cargar los datos de frecuencia histÃ³rica
@lru_cache(maxsize=1)
def cargar_frecuencia_ocurrencia():
    return pd.read_csv(RUTA_FRECUENCIA)


# Datos que seleccionarÃ¡ el usuario
class DatosOcurrencia(BaseModel):
    municipio: int = Field(ge=1, le=217)
    fecha: date
    hora: int = Field(ge=0, le=23)


@app.post("/predecir-ocurrencia")
def predecir_ocurrencia(datos: DatosOcurrencia):

    try:
        modelo = cargar_modelo_ocurrencia()
        historial = cargar_frecuencia_ocurrencia()

    except (FileNotFoundError, OSError, ValueError) as exc:
        raise HTTPException(
            status_code=503,
            detail="Modelo o datos de ocurrencia no disponibles"
        ) from exc

    # Extraer mes y dÃ­a automÃ¡ticamente
    mes = datos.fecha.month
    dia_semana = datos.fecha.weekday()

    # ==================================
    # 1. PREDICCION MACHINE LEARNING
    # ==================================

    entrada = pd.DataFrame([{
        "CVE_MUN": datos.municipio,
        "MES": mes,
        "dia_semana": dia_semana,
        "ID_HORA": datos.hora
    }])

    probabilidad = float(
        modelo.predict_proba(entrada)[0][1]
    )

    # ==================================
    # 2. FRECUENCIA HISTORICA
    # ==================================

    # Solo 2021-2024 para mantener 2025
    # fuera del periodo de entrenamiento.
    historicos = historial[
        historial["ANIO"].between(2021, 2024)
    ]

    filtrados = historicos[
        (historicos["CVE_MUN"] == datos.municipio)
        & (historicos["MES"] == mes)
        & (historicos["dia_semana"] == dia_semana)
        & (historicos["ID_HORA"] == datos.hora)
    ]

    accidentes = int(
        filtrados["accidentes"].sum()
    )

    intervalos_con_accidente = int(
        filtrados["intervalos_con_accidente"].sum()
    )

    calendario = pd.date_range(
        "2021-01-01",
        "2024-12-31",
        freq="D"
    )

    dias_comparables = calendario[
        (calendario.month == mes)
        & (calendario.dayofweek == dia_semana)
    ]

    total_intervalos = len(dias_comparables)

    frecuencia_media = (
        accidentes / total_intervalos
        if total_intervalos else 0.0
    )

    porcentaje_historico = (
        100 * intervalos_con_accidente / total_intervalos
        if total_intervalos else 0.0
    )

    # ==================================
    # 3. RECOMENDACION PREVENTIVA
    # ==================================

    # Mensaje general, no una alerta
    # calculada con umbrales arbitrarios.
    recomendacion = (
        "Conduce con precaucion, respeta los "
        "limites de velocidad, manten distancia "
        "de seguridad y evita distracciones."
    )

    # ==================================
    # 4. RESPUESTA
    # ==================================

    return {
        "municipio": datos.municipio,
        "fecha": datos.fecha.isoformat(),
        "dia_semana": DIAS[dia_semana],
        "hora": datos.hora,

        "periodo_historico": "2021-2024",
        "intervalos_analizados": total_intervalos,
        "accidentes_historicos": accidentes,
        "intervalos_con_accidente": (
            intervalos_con_accidente
        ),

        "frecuencia_media": round(
            frecuencia_media, 4
        ),

        "porcentaje_historico": round(
            porcentaje_historico, 2
        ),

        "probabilidad_estimada": round(
            probabilidad, 6
        ),

        "porcentaje_estimado": round(
            probabilidad * 100, 2
        ),

        "modelo": "Regresion logistica",
        "estado_modelo": "Experimental",
        "recomendacion": recomendacion,

        "advertencia": (
            "La frecuencia historica y la "
            "probabilidad experimental se refieren "
            "a accidentes registrados en ATUS. "
            "No predicen accidentes en tiempo real "
            "ni garantizan la seguridad vial. "
            "Las probabilidades requieren "
            "validacion adicional de calibracion."
        )
    }

