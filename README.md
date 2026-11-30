
# RutaSeguraPB
### Análisis histórico de accidentes viales en Puebla con Machine Learning y AWS

**Proyecto de análisis de datos e inteligencia artificial aplicado a la seguridad vial en Puebla, México.**

🌐 **Dashboard:** https://rutasegurapb.duckdns.org

💻 **Repositorio:** https://github.com/keiry-p/RutaSeguraPB

## 1. Descripción del proyecto

RutaSeguraPB es una aplicación web que permite explorar registros históricos de accidentes viales del estado de Puebla y realizar una clasificación experimental de gravedad mediante Machine Learning.

El sistema integra análisis de datos, una API REST, un dashboard interactivo, una base de datos PostgreSQL, visualización geoespacial y servicios de AWS.

**Importante:** el modelo no predice si ocurrirá un accidente. Estima la clasificación de gravedad de un accidente hipotético a partir de características conocidas.

## 2. Fuente de datos

Se utilizan registros de Accidentes de Tránsito Terrestre en Zonas Urbanas y Suburbanas (ATUS) del INEGI.

- Periodo: 2021–2025.
- Área de estudio: Puebla, México.
- Registros históricos analizados: 58,657.
- Municipios de Puebla: 217.
- Municipios con registros en los datos: 204.
- Municipios sin registros: 13.

Los registros nacionales originales se filtran para conservar los correspondientes al estado de Puebla.

Los archivos de datos de gran tamaño no se incluyen en GitHub. Se almacenan en Amazon S3.

## 3. Objetivos

- Analizar accidentes históricos de Puebla por municipio, día y horario.
- Visualizar las clasificaciones y tipos de accidente.
- Desarrollar y evaluar un modelo de Machine Learning para clasificar la gravedad.
- Representar información histórica mediante un mapa municipal.
- Implementar una API REST con FastAPI.
- Registrar y consultar predicciones usando PostgreSQL.
- Publicar el dashboard en una instancia Amazon EC2.

## 4. Tecnologías utilizadas

| Componente | Tecnología |
|---|---|
| Lenguaje principal | Python |
| Análisis de datos | Pandas y NumPy |
| Machine Learning | Scikit-learn |
| Modelo seleccionado | Random Forest |
| API REST | FastAPI |
| Dashboard | Streamlit |
| Base de datos | PostgreSQL y SQLAlchemy |
| Análisis geoespacial | GeoPandas y Folium |
| Almacenamiento | Amazon S3 |
| Servidor | Amazon EC2 con Ubuntu |
| Servidor web | Apache |
| Dominio dinámico | DuckDNS |
| Certificado HTTPS | Let's Encrypt |
| Control de versiones | Git y GitHub |

## 5. Arquitectura

El sistema funciona de la siguiente manera:

1. Los datos originales se descargan de INEGI.
2. Los scripts de Python filtran, revisan y preparan los registros de Puebla.
3. Los archivos procesados y el modelo entrenado se almacenan en Amazon S3.
4. La instancia EC2 ejecuta FastAPI y Streamlit.
5. FastAPI consulta los datos históricos y ejecuta las predicciones.
6. PostgreSQL almacena el historial de predicciones.
7. Streamlit presenta los formularios, las gráficas y el mapa municipal.
8. Apache publica el dashboard mediante HTTPS.

El dashboard se comunica con FastAPI mediante una conexión interna en el servidor.

## 6. Machine Learning

El modelo clasifica accidentes hipotéticos en tres categorías:

- Sólo daños.
- No fatal.
- Fatal.

Las variables utilizadas incluyen municipio, mes, día de la semana, hora, zona urbana, zona suburbana y tipo de accidente.

Se compararon modelos de clasificación y se seleccionó Random Forest.

### Resultados de evaluación

| Métrica | Resultado aproximado |
|---|---|
| Accuracy en prueba temporal 2025 | 0.730 |
| Balanced accuracy | 0.680 |
| Macro F1-score | 0.479 |

Los resultados deben interpretarse considerando el desbalance entre las clases. La categoría fatal presenta dificultades de precisión y el sistema no debe utilizarse como herramienta de decisión de seguridad vial.

## 7. Funcionalidades del dashboard

### Consulta histórica

Permite consultar los registros históricos por municipio, día de la semana y hora. Presenta el número de accidentes, su clasificación y los principales tipos registrados.

### Clasificación experimental de gravedad

Permite introducir características de un accidente hipotético y obtener una clasificación estimada mediante Random Forest.

### Historial de predicciones

Registra las predicciones realizadas y permite consultar los resultados almacenados en PostgreSQL.

### Mapa municipal

Representa los registros históricos por municipio mediante polígonos oficiales.

Los colores indican cantidades relativas de registros, no tasas de riesgo vial. Los municipios sin registros se diferencian visualmente.

## 8. Estructura general del proyecto

```text
RutaSeguraPB/
├── backend/
│   ├── main.py
│   ├── database.py
│   └── models.py
├── frontend/
│   └── app.py
├── scripts/
├── reports/
├── requirements.txt
├── .gitignore
└── README.md
```

Los datos históricos, archivos geoespaciales y modelos se descargan por separado desde el almacenamiento del proyecto en S3.

## 9. Ejecución local

Crear y activar un entorno virtual:

```bash
python -m venv .venv
```

Instalar dependencias:

```bash
python -m pip install -r requirements.txt
```

Configurar la variable `DB_PASSWORD` en un archivo `.env` local y preparar PostgreSQL.

Crear las tablas:

```bash
python scripts/crear_tablas.py
```

Iniciar FastAPI:

```bash
python -m uvicorn backend.main:app --reload
```

En otra terminal, iniciar Streamlit:

```bash
python -m streamlit run frontend/app.py
```

Direcciones locales:

- API: http://127.0.0.1:8000
- Documentación interactiva: http://127.0.0.1:8000/docs
- Dashboard: http://localhost:8501

Para ejecutar correctamente la aplicación deben estar disponibles los archivos de datos, el modelo entrenado y el GeoJSON municipal en sus rutas correspondientes.

## 10. Despliegue en AWS

El proyecto fue desplegado en una instancia EC2 con Ubuntu.

Se utilizan:

- Amazon S3 para almacenar archivos del proyecto.
- Un rol IAM para permitir la lectura desde EC2.
- PostgreSQL como base de datos de predicciones.
- Servicios systemd para iniciar FastAPI y Streamlit automáticamente.
- Apache como proxy inverso.
- DuckDNS como dominio dinámico.
- Let's Encrypt para HTTPS.

**Sitio web:** https://rutasegurapb.duckdns.org

La disponibilidad pública depende de que la instancia y el laboratorio de AWS estén activos.

## 11. Limitaciones

- Los registros ATUS utilizados no proporcionan coordenadas precisas para localizar cada accidente en una calle específica.
- El análisis geoespacial se realiza a escala municipal.
- Más registros en un municipio no significan necesariamente mayor riesgo individual.
- El modelo clasifica gravedad; no predice la ocurrencia de accidentes.
- Los resultados dependen de las características y representatividad de los datos históricos.
- La predicción de la clase fatal presenta limitaciones.
- El entorno AWS Academy puede ser temporal.

## 12. Seguridad

- Las credenciales se mantienen fuera del repositorio Git.
- El archivo `.env` se excluye mediante `.gitignore`.
- PostgreSQL y FastAPI se ejecutan internamente.
- El dashboard se publica mediante Apache y HTTPS.
- El acceso de EC2 a S3 utiliza un rol IAM.

## 13. Trabajo futuro

- Mejorar el rendimiento de los modelos de clasificación.
- Incorporar variables adicionales relacionadas con movilidad y exposición vial.
- Optimizar los tiempos de carga del mapa.
- Ampliar las pruebas automatizadas.
- Incorporar datos georreferenciados cuando estén disponibles.

## 14. Referencias

- INEGI — Accidentes de Tránsito Terrestre en Zonas Urbanas y Suburbanas (ATUS).
- INEGI — Marco Geoestadístico.
- Documentación oficial de FastAPI.
- Documentación oficial de Streamlit.
- Documentación oficial de Scikit-learn.
- Documentación oficial de AWS.

---

**RutaSeguraPB — Proyecto académico de análisis histórico de accidentes viales en Puebla, México.**
