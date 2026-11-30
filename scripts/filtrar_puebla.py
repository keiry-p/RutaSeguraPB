from pathlib import Path
import pandas as pd

# 1. Ubicación principal del proyecto
BASE_DIR = Path(__file__).resolve().parent.parent

# 2. Archivo original de INEGI
archivo_entrada = BASE_DIR / "data" / "raw" / "atus_anual_2025.csv"

# 3. Carpeta donde guardaremos los resultados
carpeta_salida = BASE_DIR / "data" / "processed"
carpeta_salida.mkdir(parents=True, exist_ok=True)

print("🚗 Iniciando procesamiento de accidentes...")

# 4. Leer los datos originales
df = pd.read_csv(
    archivo_entrada,
    encoding="utf-8-sig",
    low_memory=False
)

print("Registros nacionales:", len(df))

# 5. Filtrar los accidentes del estado de Puebla
# CVE_ENT = 21 corresponde a Puebla
df_puebla = df[
    pd.to_numeric(df["CVE_ENT"], errors="coerce") == 21
].copy()

print("Registros de Puebla:", len(df_puebla))

# 6. Mostrar estadísticas
print("\nAccidentes por día de la semana:")
print(df_puebla["DIASEMANA"].value_counts())

print("\nTipos de accidentes más frecuentes:")
print(df_puebla["TIPACCID"].value_counts().head(10))

print("\nClasificación de accidentes:")
print(df_puebla["CLASACC"].value_counts())

# 7. Guardar los registros filtrados
archivo_salida = carpeta_salida / "accidentes_puebla_2025.csv"

df_puebla.to_csv(
    archivo_salida,
    index=False,
    encoding="utf-8-sig"
)

print("\n✅ ¡Procesamiento terminado correctamente!")
print("Archivo guardado en:", archivo_salida)
