
import argparse
import pandas as pd

ARCHIVO = "data/processed/ocurrencia_intervalos.csv"

parser = argparse.ArgumentParser()
parser.add_argument("--municipio", type=int, required=True)
parser.add_argument("--fecha", type=str, required=True)
parser.add_argument("--hora", type=int, required=True)
args = parser.parse_args()

if not 1 <= args.municipio <= 217:
    parser.error("El municipio debe estar entre 1 y 217.")

if not 0 <= args.hora <= 23:
    parser.error("La hora debe estar entre 0 y 23.")

try:
    fecha = pd.Timestamp(args.fecha)
except (ValueError, TypeError):
    parser.error("Utiliza una fecha válida: AAAA-MM-DD.")

# Mes y día de la semana automáticos
mes = fecha.month
dia_semana = fecha.day_of_week

datos = pd.read_csv(ARCHIVO)

# Usamos 2021-2024 como periodo de referencia.
# Reservamos 2025 para evaluar el modelo después.
datos = datos[datos["ANIO"].between(2021, 2024)]

filtro = datos[
    (datos["CVE_MUN"] == args.municipio)
    & (datos["MES"] == mes)
    & (datos["dia_semana"] == dia_semana)
    & (datos["ID_HORA"] == args.hora)
]

accidentes = int(filtro["accidentes"].sum())
intervalos_con_accidente = int(
    filtro["intervalos_con_accidente"].sum()
)

# Contamos TODOS los días equivalentes del periodo:
# incluso aquellos sin accidentes registrados.
calendario = pd.date_range(
    "2021-01-01", "2024-12-31", freq="D"
)

intervalos = calendario[
    (calendario.month == mes)
    & (calendario.day_of_week == dia_semana)
]

total_intervalos = len(intervalos)

frecuencia_media = accidentes / total_intervalos
porcentaje = 100 * intervalos_con_accidente / total_intervalos

print("\nFRECUENCIA HISTORICA DE ACCIDENTES")
print("-----------------------------------")
print("Municipio:", args.municipio)
print("Fecha consultada:", fecha.date())
print("Hora:", f"{args.hora:02d}:00")
print("Periodo historico: 2021-2024")
print("Intervalos analizados:", total_intervalos)
print("Accidentes registrados:", accidentes)
print("Intervalos con accidentes:", intervalos_con_accidente)
print(f"Frecuencia media: {frecuencia_media:.3f}")
print(f"Porcentaje historico: {porcentaje:.2f}%")

print("\nRECOMENDACION:")
print("Conduce con precaucion y respeta las señales viales.")
print("Estos datos NO indican accidentes en tiempo real.")
