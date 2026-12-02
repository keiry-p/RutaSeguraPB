
from pathlib import Path
from datetime import date
import base64
import json
import math
import os

import folium
import geopandas as gpd
import pandas as pd
import requests
import streamlit as st

from branca.colormap import linear

# CONFIGURACIÓN-se programo la interfaz de streamlit..

st.set_page_config(
    page_title="RutaSeguraPB",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_DIR = Path(__file__).resolve().parent.parent

API_URL = os.getenv(
    "API_URL",
    "http://127.0.0.1:8000",
).rstrip("/")

RUTA_GEOJSON = (
    BASE_DIR
    / "data"
    / "geo"
    / "puebla_accidentes_municipios.geojson"
)

RUTA_FOTO = BASE_DIR / "frontend" / "assets" / "puebla.jpg"

RUTA_MAPA_IMAGEN = (
    BASE_DIR / "frontend" / "assets" / "mapa_puebla.png"
)

DIAS = [
    "Lunes",
    "Martes",
    "Miércoles",
    "Jueves",
    "Viernes",
    "Sábado",
    "Domingo",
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
    "Otro",
]

ZONAS_URBANAS = [
    "Accidente en intersección",
    "Accidente en no intersección",
    "Sin accidente en esta zona",
]

ZONAS_SUBURBANAS = [
    "Sin accidente en esta zona",
    "Accidente en carretera estatal",
    "Accidentes en otro camino",
    "Accidente en camino rural",
]


# ==================================================
# ESTILOS
# ==================================================

st.markdown(
    """
    <style>
        .stApp {
            background-color: #0e1015;
            color: #f4f4f6;
        }

        .block-container {
            padding-top: 2rem;
            padding-bottom: 3rem;
            max-width: 1250px;
        }

        section[data-testid="stSidebar"] {
            background: linear-gradient(
                180deg,
                #21151c 0%,
                #131116 100%
            );
            border-right: 1px solid #39232d;
        }

        section[data-testid="stSidebar"] .stRadio > div {
            gap: 0.45rem;
        }

        section[data-testid="stSidebar"]
        div[role="radiogroup"] label {
            width: 100%;
            padding: 11px 14px;
            border-radius: 12px;
            transition: background 0.2s ease;
        }

        section[data-testid="stSidebar"]
        div[role="radiogroup"] label:hover {
            background: #36202b;
        }

        section[data-testid="stSidebar"]
        div[role="radiogroup"] label:has(input:checked) {
            background: linear-gradient(
                90deg,
                #812039,
                #a52b49
            );
            color: white;
            font-weight: 600;
        }

       /* Ocultar los circulitos */
section[data-testid="stSidebar"]
div[role="radiogroup"] label
div[data-testid="stRadioButtonIcon"] {
    display: none !important;
}
section[data-testid="stSidebar"]
div[role="radiogroup"] label
input[type="radio"] {
    display: none !important;
}

section[data-testid="stSidebar"]
div[role="radiogroup"] label {
    width: 100%;
    cursor: pointer;
}
        section[data-testid="stSidebar"]
        div[role="radiogroup"] label
        [data-testid="stMarkdownContainer"] p {
            margin-bottom: 0;
        }

        h1, h2, h3 {
            color: #f7f4f6;
            letter-spacing: -0.5px;
        }

        h1 {
            font-weight: 800;
        }

        div[data-testid="stMetric"] {
            background: #1c1b22;
            padding: 18px;
            border: 1px solid #34303a;
            border-left: 4px solid #bd284c;
            border-radius: 14px;
        }

        div[data-testid="stMetricLabel"] {
            color: #c6c1c9;
        }

        div[data-testid="stMetricValue"] {
            color: #ffffff;
        }

        div[data-testid="stVerticalBlockBorderWrapper"] {
            border-radius: 14px;
        }

        div.stButton > button[kind="primary"],
        div.stFormSubmitButton > button[kind="primary"] {
            background: #ad284b;
            color: #ffffff;
            border: none;
            border-radius: 10px;
            font-weight: 600;
        }

        div.stButton > button[kind="primary"]:hover,
        div.stFormSubmitButton > button[kind="primary"]:hover {
            background: #ce365e;
            color: #ffffff;
        }

        div[data-testid="stAlert"] {
            border-radius: 12px;
        }

        .rs-hero {
            background: linear-gradient(
                120deg,
                #2b1621 0%,
                #16151c 55%,
                #101117 100%
            );
            border: 1px solid #3d2732;
            border-left: 4px solid #c02b50;
            padding: 30px;
            min-height: 275px;
            border-radius: 18px;
            margin-bottom: 24px;
            display: flex;
            flex-direction: column;
            justify-content: center;
        }

        .rs-hero h1 {
            margin: 0 0 12px 0;
            font-size: 2.8rem;
            line-height: 1.1;
        }

        .rs-hero p {
            margin: 0 0 5px 0;
            color: #ded7de;
            font-size: 1rem;
        }

        .rs-brand {
            font-size: 1.5rem;
            font-weight: 800;
            letter-spacing: -0.5px;
        }

        .rs-accent {
            color: #e04468;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# ==================================================
# MENÚ LATERAL
# ==================================================
if "pagina_actual" not in st.session_state:
    st.session_state["pagina_actual"] = "Inicio"
OPCIONES = [
    "Inicio",
    "Consulta histórica",
    "Estimación de gravedad",
    "Predicción de ocurrencia",
    "Mapa de accidentes",
    "Historial de predicciones",
]

ICONOS = {
    "Inicio": "⌂",
    "Consulta histórica": "⌕",
    "Estimación de gravedad": "♧",
    "Predicción de ocurrencia": "◈",
    "Mapa de accidentes": "▱",
    "Historial de predicciones": "◷",
}

with st.sidebar:

    st.markdown(
        '<div class="rs-brand">RutaSegura'
        '<span class="rs-accent">PB</span></div>',
        unsafe_allow_html=True,
    )

    st.caption("Panel de análisis vial en Puebla")
    st.divider()

    pagina = st.radio(
    "Navegación",
    OPCIONES,
    format_func=lambda opcion: (
        f"{ICONOS[opcion]}   {opcion}"
    ),
    key="pagina_actual",
    label_visibility="collapsed",


)

# ==================================================
# FUNCIONES AUXILIARES
# ==================================================

def consultar_api(ruta, parametros=None, timeout=20):
    respuesta = requests.get(
        f"{API_URL}{ruta}",
        params=parametros,
        timeout=timeout,
    )
    respuesta.raise_for_status()
    return respuesta.json()


def mostrar_encabezado(titulo, descripcion):
    st.title(titulo)
    st.caption(descripcion)
    st.divider()


def mostrar_conexion():
    try:
        datos = consultar_api("/salud", timeout=10)

        if datos.get("status") == "ok":
            st.success("API conectada correctamente")
            return True

        st.warning(
            "La API respondió con un estado inesperado."
        )

    except (
        requests.exceptions.RequestException,
        ValueError,
    ):
        st.error(
            "No se pudo conectar con FastAPI. "
            "Comprueba que el servidor esté encendido."
        )

    return False


@st.cache_data(ttl=300, show_spinner=False)
def obtener_municipios():
    datos = consultar_api("/municipios", timeout=15)
    return datos["municipios"]


def municipios_disponibles():
    try:
        municipios = obtener_municipios()

        if not municipios:
            st.error("No hay municipios disponibles.")
            st.stop()

        return municipios

    except (
        requests.exceptions.RequestException,
        KeyError,
        ValueError,
    ) as error:
        st.error(
            f"No se pudieron cargar los municipios: {error}"
        )
        st.stop()


def indice_inicial(municipios):
    return municipios.index(114) if 114 in municipios else 0


@st.cache_data(show_spinner=False)
def catalogo_municipios_geojson():
    """Relaciona las 217 claves municipales con sus nombres del GeoJSON."""
    if not RUTA_GEOJSON.exists():
        return {}
    with RUTA_GEOJSON.open("r", encoding="utf-8-sig") as archivo:
        geojson = json.load(archivo)

    nombres = {}
    for entidad in geojson.get("features", []):
        propiedades = entidad.get("properties") or {}
        clave = propiedades.get("CVE_MUN")
        nombre = propiedades.get("NOMGEO")
        if clave is None or not nombre:
            continue
        try:
            numero = int(clave)
        except (ValueError, TypeError):
            continue
        if 1 <= numero <= 217:
            nombres[numero] = str(nombre).strip()
    return nombres


def nombre_municipio(clave, catalogo):
    return catalogo.get(int(clave), f"Municipio {int(clave):03d}")


# ==================================================
# FOTOGRAFÍA DEL ENCABEZADO
# ==================================================

@st.cache_data(show_spinner=False)
def cargar_foto_base64(ruta):
    archivo = Path(ruta)

    if not archivo.exists():
        return None

    return base64.b64encode(
        archivo.read_bytes()
    ).decode("utf-8")


def mostrar_portada():
    foto_base64 = cargar_foto_base64(str(RUTA_FOTO))

    if foto_base64:

        # Aquí usamos una cadena normal, no un f-string
        # para evitar errores con las llaves del CSS.
        css_foto = """
        <style>
            .rs-hero {
                background-image:
                    linear-gradient(
                        90deg,
                        rgba(12, 12, 18, 0.96) 0%,
                        rgba(18, 13, 20, 0.82) 40%,
                        rgba(18, 13, 20, 0.18) 100%
                    ),
                    url("data:image/jpeg;base64,FOTO_AQUI");

                background-size: cover;
                background-position: center 48%;
            }
        </style>
        """

        css_foto = css_foto.replace(
            "FOTO_AQUI",
            foto_base64,
        )

        st.markdown(
            css_foto,
            unsafe_allow_html=True,
        )

    st.markdown(
        """
        <div class="rs-hero">
            <h1>
                RutaSegura<span style="color:#e04468;">PB</span>
            </h1>
            <p><strong>Panel de análisis vial en Puebla</strong></p>
            <p>
                Consulta accidentes históricos, estima su
                gravedad y explora su distribución por municipio.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ==================================================
# DATOS GEOGRÁFICOS
# ==================================================

@st.cache_data(show_spinner=False)
def cargar_geojson(ruta):
    geo = gpd.read_file(ruta)
    geo = geo.to_crs(epsg=4326)

    geo["total_accidentes"] = pd.to_numeric(
        geo["total_accidentes"],
        errors="coerce",
    )

    geo["accidentes_texto"] = (
        geo["total_accidentes"].apply(
            lambda valor: (
                "Sin registros"
                if pd.isna(valor)
                else f"{int(valor):,}"
            )
        )
    )

    return geo


@st.cache_data(show_spinner=False)
def obtener_html_mapa(ruta):
    geo = cargar_geojson(ruta)

    maximo = geo["total_accidentes"].max()

    if pd.isna(maximo) or maximo <= 0:
        maximo = 1

    escala = linear.YlOrRd_09.scale(
        0,
        math.log1p(maximo),
    )

    mapa = folium.Map(
        location=[19.0, -98.0],
        zoom_start=8,
        tiles=None,
        control_scale=False,
    )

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
            "fillOpacity": 0.85,
        }

    folium.GeoJson(
        geo.to_json(),
        name="Municipios de Puebla",
        style_function=estilo_municipio,
        tooltip=folium.GeoJsonTooltip(
            fields=[
                "NOMGEO",
                "accidentes_texto",
            ],
            aliases=[
                "Municipio:",
                "Accidentes registrados:",
            ],
            sticky=True,
        ),
    ).add_to(mapa)

    minx, miny, maxx, maxy = geo.total_bounds

    mapa.fit_bounds(
        [
            [miny, minx],
            [maxy, maxx],
        ],
        padding=[8, 8],
    )

    return mapa.get_root().render()


# ==================================================
# PÁGINA: INICIO
# ==================================================

if pagina == "Inicio":

    mostrar_portada()
    
    st.markdown("### Resumen general")

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.metric("Accidentes registrados", "58,657")

    with c2:
        st.metric("Municipios de Puebla", "217")

    with c3:
        st.metric("Con registros", "204")

    with c4:
        st.metric("Periodo", "2021–2025")

    st.write("")
    st.markdown(
        "### ¿Qué puedes hacer en RutaSeguraPB?"
    )

    izquierda, derecha = st.columns([1.15, 1])

    with izquierda:

        with st.container(border=True):
            st.markdown("#### ⌕ Consulta histórica")
            st.write(
                "Explora accidentes registrados por "
                "municipio, día y hora."
            )

        with st.container(border=True):
            st.markdown("#### ✧ Estimación de gravedad")
            st.write(
                "Clasifica la gravedad de un accidente "
                "según sus características."
            )

        with st.container(border=True):
            st.markdown("#### 🚗 Predicción de ocurrencia")
            st.write(
                "Consulta la frecuencia histórica y una estimación "
                "experimental de accidentes registrados por municipio, "
                "fecha y hora."
            )

        with st.container(border=True):
            st.markdown("#### ◇ Mapa municipal")
            st.write(
                "Visualiza la distribución histórica "
                "de accidentes en Puebla."
            )

    with derecha:

        with st.container(border=True):

            st.markdown(
                "#### Accidentes por municipio"
            )

            if RUTA_MAPA_IMAGEN.exists():
                st.image(
                    str(RUTA_MAPA_IMAGEN),
                    use_container_width=True,
                )
            else:
                st.info(
                    "Vista previa del mapa no disponible."
                )

            st.caption(
                "Distribución histórica de accidentes "
                "en los municipios de Puebla."
            )


# ==================================================
# PÁGINA: CONSULTA HISTÓRICA
# ==================================================

elif pagina == "Consulta histórica":

    mostrar_encabezado(
        "Consulta histórica",
        "Accidentes registrados por municipio, día y hora.",
    )

    municipios = municipios_disponibles()

    col1, col2, col3 = st.columns(3)

    with col1:
        municipio = st.selectbox(
            "Clave del municipio",
            municipios,
            index=indice_inicial(municipios),
        )

    with col2:
        dia = st.selectbox(
            "Día de la semana",
            DIAS,
            index=4,
        )

    with col3:
        hora = st.selectbox(
            "Hora",
            range(24),
            index=18,
            format_func=lambda h: f"{h:02d}:00",
        )

    if st.button(
        "Consultar accidentes",
        type="primary",
    ):
        try:
            datos = consultar_api(
                "/analisis",
                parametros={
                    "municipio": municipio,
                    "dia": dia,
                    "hora": hora,
                },
                timeout=30,
            )

            st.session_state["consulta_historica"] = datos

        except requests.exceptions.RequestException as error:
            st.error(
                f"No se pudo realizar la consulta: {error}"
            )

    if "consulta_historica" in st.session_state:

        datos = st.session_state["consulta_historica"]

        st.divider()
        st.subheader("Resultados históricos")

        st.metric(
            "Accidentes registrados",
            datos["total_accidentes"],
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
            st.markdown("#### Clasificación")

            if datos["clasificacion"]:
                serie = pd.Series(
                    datos["clasificacion"],
                    name="Accidentes",
                )
                st.bar_chart(serie)
            else:
                st.info(
                    "Sin registros para esta consulta."
                )

        with col_b:
            st.markdown("#### Tipos de accidente")

            if datos["tipos_accidente"]:
                serie = pd.Series(
                    datos["tipos_accidente"],
                    name="Accidentes",
                )
                st.bar_chart(serie)
            else:
                st.info(
                    "Sin registros para esta consulta."
                )

        st.caption(
            "Resultados históricos. No representan "
            "una predicción de riesgo futuro."
        )


# ==================================================
# PÁGINA: ESTIMACIÓN DE GRAVEDAD
# ==================================================

elif pagina == "Estimación de gravedad":

    mostrar_encabezado(
        "Estimación de gravedad",
        "Clasificación de un accidente según sus características.",
    )

    municipios = municipios_disponibles()

    st.warning(
        "El modelo estima la gravedad de un accidente. "
        "No predice si ocurrirá."
    )

    with st.form("formulario_ml"):

        izquierda, derecha = st.columns(2)

        with izquierda:

            municipio_ml = st.selectbox(
                "Municipio",
                municipios,
                index=indice_inicial(municipios),
                key="municipio_ml",
            )

            mes_ml = st.selectbox(
                "Mes",
                range(1, 13),
                index=10,
            )

            dia_ml = st.selectbox(
                "Día de la semana",
                DIAS,
                index=4,
                key="dia_ml",
            )

            hora_ml = st.selectbox(
                "Hora",
                range(24),
                index=18,
                format_func=lambda h: f"{h:02d}:00",
                key="hora_ml",
            )

        with derecha:

            urbana_ml = st.selectbox(
                "Zona urbana",
                ZONAS_URBANAS,
            )

            suburbana_ml = st.selectbox(
                "Zona suburbana",
                ZONAS_SUBURBANAS,
            )

            tipo_ml = st.selectbox(
                "Tipo de accidente",
                TIPOS,
            )

        enviar = st.form_submit_button(
            "Estimar gravedad",
            type="primary",
        )

    if enviar:

        entrada = {
            "CVE_MUN": municipio_ml,
            "MES": mes_ml,
            "ID_HORA": hora_ml,
            "DIASEMANA": dia_ml,
            "URBANA": urbana_ml,
            "SUBURBANA": suburbana_ml,
            "TIPACCID": tipo_ml,
        }

        try:
            respuesta = requests.post(
                f"{API_URL}/predecir",
                json=entrada,
                timeout=30,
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

        st.divider()
        st.success(
            "Predicción realizada correctamente"
        )

        st.metric(
            "Clasificación estimada",
            resultado["clasificacion_estimada"],
        )

        st.caption(
            f"Modelo: {resultado['modelo']} · "
            f"Versión: {resultado['version']}"
        )

        st.info(
            resultado["advertencia"]
        )


# ==================================================
# PÁGINA: PREDICCIÓN DE OCURRENCIA (EXPERIMENTAL)
# ==================================================

elif pagina == "Predicción de ocurrencia":

    mostrar_encabezado(
        "Asistente de precaución vial",
        "Consulta antecedentes y una estimación experimental de accidentes "
        "registrados para el municipio, fecha y hora que elijas.",
    )

    st.caption(
        "No consultamos el tráfico en vivo ni sabemos qué calles forman tu ruta. "
        "Este servicio no sustituye las alertas oficiales de tránsito."
    )

    catalogo_oc = catalogo_municipios_geojson()
    if len(catalogo_oc) != 217:
        st.warning(
            "No se pudieron leer los nombres de los 217 municipios "
            "desde el GeoJSON. Revisaremos el catálogo antes de usar esta sección."
        )
        st.stop()

    with st.form("formulario_ocurrencia"):
        col_municipio, col_fecha, col_hora = st.columns(3)

        with col_municipio:
            municipio_oc = st.selectbox(
                "Municipio de Puebla",
                options=sorted(catalogo_oc, key=lambda m: catalogo_oc[m].casefold()),
                index=None,
                placeholder="Elige un municipio",
                format_func=lambda m: f"{catalogo_oc[m]}, Puebla",
                key="municipio_ocurrencia",
            )

        with col_fecha:
            fecha_oc = st.date_input(
                "Fecha de consulta",
                value=date.today(),
                key="fecha_ocurrencia",
            )

        with col_hora:
            hora_oc = st.selectbox(
                "Hora",
                options=list(range(24)),
                index=18,
                format_func=lambda h: f"{h:02d}:00 a {h:02d}:59",
                key="hora_ocurrencia",
            )

        consultar_ocurrencia = st.form_submit_button(
            "Consultar precaución vial",
            type="primary",
        )

    if consultar_ocurrencia:
        st.session_state.pop("resultado_ocurrencia", None)
        if municipio_oc is None:
            st.warning("Selecciona un municipio para realizar la consulta.")
        else:
            entrada_oc = {
                "municipio": int(municipio_oc),
                "fecha": fecha_oc.isoformat(),
                "hora": int(hora_oc),
            }
            try:
                with st.spinner("Revisando antecedentes de accidentes..."):
                    respuesta_oc = requests.post(
                        f"{API_URL}/predecir-ocurrencia",
                        json=entrada_oc,
                        timeout=30,
                    )
                    respuesta_oc.raise_for_status()
                    resultado_oc = respuesta_oc.json()

                st.session_state["resultado_ocurrencia"] = resultado_oc

            except requests.exceptions.RequestException as error:
                st.error(
                    "No se pudo consultar la información. Comprueba que "
                    "FastAPI esté encendido. "
                    f"Detalle: {error}"
                )
            except (ValueError, KeyError) as error:
                st.error(f"La API devolvió datos inesperados: {error}")

    if "resultado_ocurrencia" in st.session_state:
        r = st.session_state["resultado_ocurrencia"]
        nombre_oc = nombre_municipio(r["municipio"], catalogo_oc)
        numero_positivos = int(r["intervalos_con_accidente"])
        porcentaje_modelo = float(r["porcentaje_estimado"])

        st.divider()
        st.subheader(f"🚗 Consulta para {nombre_oc}, Puebla")
        st.caption(
            f"{r['dia_semana']} {r['fecha']} · "
            f"{int(r['hora']):02d}:00 a {int(r['hora']):02d}:59"
        )

        # Indicador visual de PRECAUCIÓN, no semáforo de seguridad vial.
        # Bandas de presentación provisionales inspiradas en el prototipo;
        # NO son umbrales validados de riesgo individual.
        if porcentaje_modelo < 5:
            color_nivel = "#56c878"
            nombre_nivel = "Bajo"
        elif porcentaje_modelo < 20:
            color_nivel = "#f3cc56"
            nombre_nivel = "Medio"
        else:
            color_nivel = "#f25160"
            nombre_nivel = "Alto"

        # Los datos municipales vienen de un GeoJSON local; escapamos el texto
        # antes de incorporarlo al diseño HTML.

        st.markdown(
            f"""
            <style>
                .rs-panel-risk {{
                    display: grid;
                    grid-template-columns: minmax(160px, 0.9fr) minmax(260px, 1.6fr) minmax(235px, 1.2fr);
                    gap: 22px;
                    align-items: center;
                    background: #1d1b24;
                    border: 1px solid #45404b;
                    border-radius: 16px;
                    padding: 24px;
                    margin-top: 16px;
                    margin-bottom: 18px;
                }}
                .rs-risk-ring {{
                    width: 170px;
                    height: 170px;
                    border: 13px solid {color_nivel};
                    border-radius: 50%;
                    display: flex;
                    flex-direction: column;
                    align-items: center;
                    justify-content: center;
                    margin: auto;
                    text-align: center;
                    box-shadow: 0 0 26px {color_nivel}22;
                    gap: 5px;
                }}
                .rs-risk-ring small {{ color: #e6e1e7; font-size: 14px; }}
                .rs-risk-ring strong {{ color: #fff; font-size: 30px; line-height: 1.1; }}
                .rs-risk-ring span {{ color: {color_nivel}; font-size: 24px; }}
                .rs-risk-pct {{
                    border-left: 1px solid #4a414d;
                    padding-left: 24px;
                }}
                .rs-risk-pct strong {{
                    font-size: clamp(40px, 5vw, 68px);
                    color: white;
                    display: block;
                    margin: 8px 0;
                }}
                .rs-risk-title {{ font-size: 17px; color: white; font-weight: 700; }}
                .rs-risk-muted {{ color: #c8c0ca; font-size: 13px; line-height: 1.55; }}
                .rs-risk-legend {{
                    border-left: 1px solid #4a414d;
                    padding-left: 24px;
                }}
                .rs-risk-legend b {{ color: white; font-size: 14px; }}
                .rs-legend-item {{
                    display: flex;
                    gap: 10px;
                    align-items: start;
                    margin-top: 12px;
                    color: #d5cfda;
                    font-size: 13px;
                }}
                .rs-legend-dot {{
                    width: 19px; height: 19px; border-radius: 50%;
                    flex-shrink: 0; margin-top: 2px;
                }}
                @media (max-width: 940px) {{
                    .rs-panel-risk {{ grid-template-columns: 1fr; text-align: center; }}
                    .rs-risk-pct, .rs-risk-legend {{
                        border-left: 0; border-top: 1px solid #4a414d;
                        padding: 18px 0 0;
                    }}
                    .rs-legend-item {{ text-align: left; }}
                }}
            </style>
            <div class="rs-panel-risk">
                <div>
                    <div class="rs-risk-ring">
                        <small>Nivel visual de<br>precaución</small>
                        <strong>{nombre_nivel}</strong>
                        <span>🚗</span>
                    </div>
                </div>
                <div class="rs-risk-pct">
                    <div class="rs-risk-title">Probabilidad estimada de accidente registrado</div>
                    <strong>{porcentaje_modelo:.2f}%</strong>
                    <div class="rs-risk-muted">
                        Estimación experimental de un accidente registrado durante
                        la hora seleccionada en el municipio completo.<br>
                        <b>No es el riesgo personal ni una alerta en tiempo real.</b>
                    </div>
                </div>
                <div class="rs-risk-legend">
                    <b>Guía visual provisional</b>
                    <div class="rs-legend-item"><i class="rs-legend-dot" style="background:#56c878"></i>
                        <div><b>Menos de 5%</b><br>Precaución habitual</div></div>
                    <div class="rs-legend-item"><i class="rs-legend-dot" style="background:#f3cc56"></i>
                        <div><b>De 5% a menos de 20%</b><br>Mayor atención</div></div>
                    <div class="rs-legend-item"><i class="rs-legend-dot" style="background:#f25160"></i>
                        <div><b>Desde 20%</b><br>Precaución reforzada</div></div>
                    <p class="rs-risk-muted" style="margin-top:14px">
                        Colores ilustrativos, no umbrales de seguridad validados.
                        Verde no significa que no haya peligro.
                    </p>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if numero_positivos > 0:
            st.info(
                f"🚗 **Conduce con precaución en {nombre_oc}, Puebla.** "
                "Existen antecedentes de accidentes registrados para horarios "
                "similares. Respeta los límites de velocidad y evita distracciones."
            )
        else:
            st.info(
                f"🚗 **Conduce con precaución en {nombre_oc}, Puebla.** "
                "No encontramos antecedentes registrados en horarios similares; "
                "eso no significa que el trayecto esté libre de accidentes."
            )

        st.caption(
            "El indicador de color es solo una guía visual experimental, no una "
            "clasificación validada de riesgo. La consulta cubre el municipio "
            "completo, no calles o rutas; no detecta accidentes actuales."
        )

        # Información histórica expresada en lenguaje sencillo.
        with st.expander("📊 ¿En qué se basa este resultado?", expanded=False):
            st.write(
                f"**{nombre_oc}, Puebla** · Datos de {r['periodo_historico']}"
            )
            c1, c2 = st.columns(2)
            with c1:
                st.metric(
                    "Accidentes registrados en días y horas similares",
                    int(r["accidentes_historicos"]),
                )
            with c2:
                st.metric(
                    "Días similares revisados",
                    int(r["intervalos_analizados"]),
                )

            dias_con_registros = numero_positivos
            dias_revisados = int(r["intervalos_analizados"])
            if dias_con_registros == 0:
                st.write(
                    f"Revisamos **{dias_revisados} días** de años anteriores que "
                    "coinciden con el mes, día de la semana y la hora de tu consulta. "
                    "No encontramos accidentes reportados durante esa hora. "
                    "Esto **no significa que sea seguro conducir** ni que no hayan ocurrido accidentes."
                )
            else:
                st.write(
                    f"Revisamos **{dias_revisados} días** de años anteriores que "
                    "coinciden con el mes, día de la semana y la hora de tu consulta. "
                    f"En **{dias_con_registros} de esos días** hubo al menos un accidente "
                    "registrado durante esa hora."
                )

            st.caption(
                "Las cifras históricas muestran registros pasados; el porcentaje "
                "grande de arriba proviene de un modelo de Machine Learning. "
                "Es una estimación experimental, puede tener errores y no indica "
                "el riesgo personal ni las condiciones actuales del tránsito."
            )

        st.info(
            "Consulta las condiciones actuales de las vías antes de viajar "
            "y mantén siempre las precauciones al conducir."
        )


# ==================================================
# PÁGINA: MAPA DE ACCIDENTES
# ==================================================

elif pagina == "Mapa de accidentes":

    mostrar_encabezado(
        "Mapa de accidentes por municipio",
        "Distribución histórica de accidentes en Puebla.",
    )

    if RUTA_GEOJSON.exists():

        try:
            with st.spinner(
                "Preparando el mapa municipal..."
            ):
                geo = cargar_geojson(
                    str(RUTA_GEOJSON)
                )

                html_mapa = obtener_html_mapa(
                    str(RUTA_GEOJSON)
                )

            total_municipios = len(geo)

            con_registros = int(
                geo["total_accidentes"].notna().sum()
            )

            sin_registros = (
                total_municipios - con_registros
            )

            m1, m2, m3 = st.columns(3)

            m1.metric(
                "Municipios",
                total_municipios,
            )

            m2.metric(
                "Con registros",
                con_registros,
            )

            m3.metric(
                "Sin registros",
                sin_registros,
            )

            # Mapa interactivo optimizado
            st.components.v1.html(
                html_mapa,
                height=560,
                scrolling=False,
            )

            st.markdown(
                "🟨 **Menos registros** · "
                "🟧 **Intermedios** · "
                "🟥 **Más registros** · "
                "⬜ **Sin registros**"
            )

            st.caption(
                "Los colores muestran cantidades históricas, "
                "no niveles de riesgo."
            )



        except (
            OSError,
            ValueError,
            KeyError,
        ) as error:
            st.error(
                f"No se pudo cargar el mapa: {error}"
            )

    else:
        st.warning(
            "No se encontró el archivo GeoJSON municipal."
        )


# ==================================================
# PÁGINA: HISTORIAL DE PREDICCIONES
# ==================================================

elif pagina == "Historial de predicciones":

    mostrar_encabezado(
        "Historial de predicciones",
        "Últimas predicciones guardadas en PostgreSQL.",
    )

    if st.button(
        "Actualizar historial",
        type="primary",
    ):
        try:
            datos = consultar_api(
                "/historial",
                timeout=15,
            )

            st.session_state["historial"] = (
                datos.get("predicciones", [])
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
                "fecha_consulta",
            ]

            tabla = pd.DataFrame(registros)

            st.dataframe(
                tabla[columnas],
                use_container_width=True,
                hide_index=True,
            )

            st.caption(
                f"{len(registros)} predicciones encontradas."
            )

        else:
            st.info(
                "Todavía no hay predicciones guardadas."
            )

    else:
        st.info(
            "Presiona 'Actualizar historial' "
            "para consultar las predicciones."
        )
st.markdown(
    """
    <div style="
        margin-top: 55px;
        padding-top: 18px;
        border-top: 1px solid #39232d;
        text-align: center;
        color: #88818b;
        font-size: 12px;
    ">
        © 2026 RutaSeguraPB
    </div>
    """,
    unsafe_allow_html=True,
)