from pathlib import Path
import math
import os

import folium
import geopandas as gpd
import pandas as pd
import requests
import streamlit as st

from branca.colormap import linear
from streamlit_folium import st_folium


# ==========================================
# CONFIGURACIÓN
# ==========================================

st.set_page_config(
    page_title="RutaSegura MX",
    page_icon="🚗",
    layout="wide"
)

API_URL = os.getenv(
    "API_URL",
    "http://127.0.0.1:8000"
).rstrip("/")

BASE_DIR = Path(__file__).resolve().parent.parent

RUTA_GEOJSON = (
    BASE_DIR
    / "data"
    / "geo"
    / "puebla_accidentes_municipios.geojson"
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

TIPOS = [
    "Colisión con vehículo automotor",
    "Colisión con motocicleta",
    "Colisión con peatón (atropellamiento)",
    "Colisión con objeto fijo",
    "Salida del camino",
    "Volcadura",
    "Colisión con ciclista",
    "Caída de pasajero",
    "Otro"
]

ZONAS_URBANAS = [
    "Accidente en intersección",
    "Accidente en no intersección",
    "Sin accidente en esta zona"
]

ZONAS_SUBURBANAS = [
    "Sin accidente en esta zona",
    "Accidente en carretera estatal",
    "Accidentes en otro camino",
    "Accidente en camino rural"
]


# ==========================================
# CARGAR DATOS GEOGRÁFICOS
# ==========================================

@st.cache_data(show_spinner=False)
def cargar_geojson(ruta):
    geo = gpd.read_file(ruta)

    geo = geo.to_crs(epsg=4326)

    geo["total_accidentes"] = pd.to_numeric(
        geo["total_accidentes"],
        errors="coerce"
    )

    geo["accidentes_texto"] = (
        geo["total_accidentes"].apply(
            lambda n: (
                "Sin registros"
                if pd.isna(n)
                else f"{int(n):,}"
            )
        )
    )

    return geo


# ==========================================
# ENCABEZADO
# ==========================================

st.title("🚗 RutaSegura MX")

st.subheader(
    "Análisis histórico de accidentes viales en Puebla"
)

st.write(
    "Explora registros oficiales de INEGI de 2021 a 2025 "
    "por municipio, día y horario."
)


# ==========================================
# CONEXIÓN CON FASTAPI
# ==========================================

try:
    respuesta = requests.get(
        f"{API_URL}/salud",
        timeout=10
    )

    respuesta.raise_for_status()

    if respuesta.json().get("status") == "ok":
        st.success("✅ Conexión exitosa con FastAPI")
    else:
        st.warning(
            "La API respondió con un estado inesperado."
        )

except requests.exceptions.RequestException:
    st.error(
        "No se pudo conectar con FastAPI. "
        "Comprueba que el servidor esté encendido."
    )
    st.stop()


# ==========================================
# MUNICIPIOS DISPONIBLES
# ==========================================

try:
    respuesta = requests.get(
        f"{API_URL}/municipios",
        timeout=15
    )

    respuesta.raise_for_status()

    municipios = respuesta.json()["municipios"]

    if not municipios:
        st.error(
            "La API no devolvió municipios disponibles."
        )
        st.stop()

except (
    requests.exceptions.RequestException,
    KeyError,
    ValueError
) as error:
    st.error(
        f"No se pudieron cargar los municipios: {error}"
    )
    st.stop()


indice_municipio = (
    municipios.index(114)
    if 114 in municipios
    else 0
)


# ==========================================
# CONSULTA HISTÓRICA
# ==========================================

st.divider()

st.header("🔎 Consultar accidentes viales")

col1, col2, col3 = st.columns(3)

with col1:
    municipio = st.selectbox(
        "Clave del municipio",
        municipios,
        index=indice_municipio
    )

with col2:
    dia = st.selectbox(
        "Día de la semana",
        DIAS,
        index=4
    )

with col3:
    hora = st.selectbox(
        "Hora",
        range(24),
        index=18,
        format_func=lambda h: f"{h:02d}:00"
    )


if st.button(
    "Consultar accidentes",
    type="primary"
):
    try:
        respuesta = requests.get(
            f"{API_URL}/analisis",
            params={
                "municipio": municipio,
                "dia": dia,
                "hora": hora
            },
            timeout=30
        )

        respuesta.raise_for_status()

        st.session_state["consulta_historica"] = (
            respuesta.json()
        )

    except requests.exceptions.RequestException as error:
        st.error(
            f"Error al consultar los datos: {error}"
        )


if "consulta_historica" in st.session_state:

    datos = st.session_state["consulta_historica"]

    st.subheader("📊 Resultados históricos")

    st.metric(
        "Accidentes registrados",
        datos["total_accidentes"]
    )

    st.caption(
        f"Municipio {datos['municipio']} · "
        f"{datos['dia']} · "
        f"{datos['hora']:02d}:00 a "
        f"{datos['hora']:02d}:59 · "
        f"{datos['periodo']}"
    )

    col_a, col_b = st.columns(2)

    with col_a:
        st.markdown("**Clasificación**")

        if datos["clasificacion"]:

            tabla = pd.Series(
                datos["clasificacion"],
                name="Accidentes"
            )

            st.bar_chart(tabla)

        else:
            st.info(
                "Sin registros para esta consulta."
            )

    with col_b:
        st.markdown("**Tipos de accidente**")

        if datos["tipos_accidente"]:

            tabla = pd.Series(
                datos["tipos_accidente"],
                name="Accidentes"
            )

            st.bar_chart(tabla)

        else:
            st.info(
                "Sin registros para esta consulta."
            )

    st.caption(
        "Estos resultados son registros históricos. "
        "No representan una predicción de riesgo futuro."
    )


# ==========================================
# MACHINE LEARNING
# ==========================================

st.divider()

st.header(
    "🧠 Clasificación experimental de gravedad"
)

st.write(
    "Selecciona las características de un accidente "
    "hipotético para estimar su gravedad."
)

st.warning(
    "Este modelo no predice si ocurrirá un accidente. "
    "Clasifica la gravedad de un accidente hipotético "
    "con características conocidas."
)


with st.form("formulario_ml"):

    izquierda, derecha = st.columns(2)

    with izquierda:

        municipio_ml = st.selectbox(
            "Municipio",
            municipios,
            index=indice_municipio,
            key="municipio_ml"
        )

        mes_ml = st.selectbox(
            "Mes",
            range(1, 13),
            index=10
        )

        dia_ml = st.selectbox(
            "Día de la semana",
            DIAS,
            index=4,
            key="dia_ml"
        )

        hora_ml = st.selectbox(
            "Hora",
            range(24),
            index=18,
            format_func=lambda h: f"{h:02d}:00",
            key="hora_ml"
        )

    with derecha:

        urbana_ml = st.selectbox(
            "Zona urbana",
            ZONAS_URBANAS
        )

        suburbana_ml = st.selectbox(
            "Zona suburbana",
            ZONAS_SUBURBANAS
        )

        tipo_ml = st.selectbox(
            "Tipo de accidente",
            TIPOS
        )

    enviar = st.form_submit_button(
        "Predecir gravedad",
        type="primary"
    )


if enviar:

    entrada = {
        "CVE_MUN": municipio_ml,
        "MES": mes_ml,
        "ID_HORA": hora_ml,
        "DIASEMANA": dia_ml,
        "URBANA": urbana_ml,
        "SUBURBANA": suburbana_ml,
        "TIPACCID": tipo_ml
    }

    try:
        respuesta = requests.post(
            f"{API_URL}/predecir",
            json=entrada,
            timeout=30
        )

        respuesta.raise_for_status()

        st.session_state["ultima_prediccion"] = (
            respuesta.json()
        )

    except requests.exceptions.RequestException as error:
        st.error(
            f"No se pudo realizar la predicción: {error}"
        )


if "ultima_prediccion" in st.session_state:

    resultado = st.session_state["ultima_prediccion"]

    st.success(
        "✅ Predicción realizada correctamente"
    )

    st.metric(
        "Clasificación estimada",
        resultado["clasificacion_estimada"]
    )

    st.caption(
        f"Modelo: {resultado['modelo']} · "
        f"Versión: {resultado['version']}"
    )

    st.info(
        resultado["advertencia"]
    )


# ==========================================
# HISTORIAL DE PREDICCIONES
# ==========================================

st.divider()

st.header("📋 Historial de predicciones")

st.caption(
    "Últimos resultados experimentales "
    "guardados en PostgreSQL."
)


if st.button("🔄 Actualizar historial"):

    try:
        respuesta = requests.get(
            f"{API_URL}/historial",
            timeout=15
        )

        respuesta.raise_for_status()

        st.session_state["historial"] = (
            respuesta.json().get("predicciones", [])
        )

    except requests.exceptions.RequestException as error:
        st.error(
            f"No se pudo cargar el historial: {error}"
        )


if "historial" in st.session_state:

    registros = st.session_state["historial"]

    if registros:

        columnas = [
            "id",
            "municipio",
            "mes",
            "dia_semana",
            "hora",
            "tipo_accidente",
            "clasificacion_estimada",
            "fecha_consulta"
        ]

        tabla = pd.DataFrame(registros)

        st.dataframe(
            tabla[columnas],
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            f"✅ {len(registros)} predicciones encontradas"
        )

    else:
        st.info(
            "Todavía no hay predicciones guardadas."
        )


# ==========================================
# MAPA MUNICIPAL DE PUEBLA
# ==========================================

st.divider()

st.header(
    "🗺️ Mapa de accidentes por municipio"
)

st.caption(
    "Puebla · INEGI ATUS 2021–2025 · "
    "Límites municipales oficiales"
)


if RUTA_GEOJSON.exists():

    try:
        geo = cargar_geojson(
            str(RUTA_GEOJSON)
        )

        total_municipios = len(geo)

        con_registros = int(
            geo["total_accidentes"].notna().sum()
        )

        sin_registros = (
            total_municipios - con_registros
        )

        # Indicadores arriba del mapa
        m1, m2, m3 = st.columns(3)

        m1.metric(
            "Municipios",
            total_municipios
        )

        m2.metric(
            "Con registros",
            con_registros
        )

        m3.metric(
            "Sin registros",
            sin_registros
        )

        # Escala logarítmica de colores
        maximo = geo["total_accidentes"].max()

        if pd.isna(maximo):
            maximo = 1

        escala = linear.YlOrRd_09.scale(
            0,
            math.log1p(maximo)
        )

        # Crear mapa sin proveedor externo
        mapa = folium.Map(
            location=[19.0, -98.0],
            zoom_start=8,
            tiles=None,
            control_scale=False
        )

        # Colorear los municipios
        def estilo_municipio(feature):

            valor = feature["properties"].get(
                "total_accidentes"
            )

            if valor is None or pd.isna(valor):
                color = "#B0B0B0"
            else:
                color = escala(
                    math.log1p(float(valor))
                )

            return {
                "fillColor": color,
                "color": "#666666",
                "weight": 0.5,
                "fillOpacity": 0.85
            }

        # Dibujar polígonos municipales
        folium.GeoJson(
            geo.to_json(),
            name="Municipios de Puebla",
            style_function=estilo_municipio,
            tooltip=folium.GeoJsonTooltip(
                fields=[
                    "NOMGEO",
                    "accidentes_texto"
                ],
                aliases=[
                    "Municipio:",
                    "Accidentes registrados:"
                ],
                sticky=True
            )
        ).add_to(mapa)

        # Ajustar el encuadre a Puebla
        minx, miny, maxx, maxy = (
            geo.total_bounds
        )

        mapa.fit_bounds(
            [
                [miny, minx],
                [maxy, maxx]
            ],
            padding=[8, 8]
        )

        # Mostrar mapa compacto
        st_folium(
            mapa,
            width=850,
            height=420,
            returned_objects=[],
            key="mapa_puebla"
        )

        # Leyenda resumida
        st.markdown(
            "🟨 **Menos registros** · "
            "🟧 **Intermedios** · "
            "🟥 **Más registros** · "
            "⬜ **Sin registros**"
        )

        st.caption(
            "Los colores siguen una escala continua "
            "logarítmica. Los municipios grises "
            "no tienen registros en nuestro dataset."
        )

        # Información desplegable
        with st.expander(
            "ℹ️ ¿Cómo interpretar el mapa?"
        ):

            st.write(
                "Cada figura representa un municipio "
                "de Puebla. Pasa el cursor sobre ella "
                "para conocer el nombre del municipio "
                "y el número de accidentes registrados."
            )

            st.write(
                "Utiliza los botones + y − para "
                "acercar o alejar el mapa."
            )

            st.write(
                "Los tonos más intensos representan "
                "mayores cantidades históricas de "
                "accidentes, no mayor probabilidad "
                "de accidente por viaje."
            )

            st.caption(
                "Fuente: INEGI ATUS 2021–2025 y "
                "Marco Geoestadístico 2025. "
                "Los datos no incluyen coordenadas "
                "exactas de cada accidente. "
                "Los municipios grises no deben "
                "considerarse automáticamente seguros."
            )

    except (
        OSError,
        ValueError,
        KeyError
    ) as error:

        st.error(
            f"No se pudo cargar el mapa municipal: {error}"
        )

else:

    st.warning(
        "Falta el archivo GeoJSON municipal. "
        "Ejecuta: python scripts/preparar_mapa.py"
    )