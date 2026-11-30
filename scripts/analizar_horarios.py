from pathlib import Path
import pandas as pd

# Ruta del proyecto
BASE_DIR = Path(__file__).resolve().parent.parent

archivo = (
    BASE_DIR / "data" / "processed"
    / "accidentes_puebla_2021_2025.csv"
)

# Cargar nuestros datos
df = pd.read_csv(
    archivo,
    encoding="utf-8-sig",
    low_memory=False
)

print("RUTASEGURA MX - ANÁLISIS DE HORARIOS")
print("=" * 45)

# Consulta: viernes a las 18:00
dia = "Viernes"
hora = 18

df_consulta = df[
    (df["DIASEMANA"] == dia) &
    (df["ID_HORA"] == hora)
].copy()

print(f"\nConsulta: {dia} a las {hora}:00")
print("Accidentes registrados:", len(df_consulta))

# Distribución por municipio
print("\nMunicipios con más registros:")
print(
    df_consulta["CVE_MUN"]
    .value_counts()
    .head(10)
)

# Gravedad de los accidentes
print("\nClasificación de los accidentes:")
print(
    df_consulta["CLASACC"]
    .value_counts()
)

# Tipos de accidentes
print("\nTipos más frecuentes:")
print(
    df_consulta["TIPACCID"]
    .value_counts()
    .head(5)
)

print("\nAnálisis completado.")
