
import boto3
from botocore.exceptions import BotoCoreError, ClientError, ProfileNotFound

# Configuración de AWS Academy
PERFIL = "rutasegura-lab"
REGION = "us-east-1"

BUCKET = "aws-academy-datacenter-bucket-23-02-003"
CARPETA = "rutasegura-mx/"

print("☁️ Probando conexión con AWS S3...")

try:
    # Usar las credenciales temporales guardadas en Windows
    sesion = boto3.Session(
        profile_name=PERFIL,
        region_name=REGION
    )

    s3 = sesion.client("s3")

    # Consultar únicamente los archivos de nuestro proyecto
    respuesta = s3.list_objects_v2(
        Bucket=BUCKET,
        Prefix=CARPETA
    )

    archivos = [
        objeto["Key"]
        for objeto in respuesta.get("Contents", [])
        if not objeto["Key"].endswith("/")
    ]

    # Comprobar que encontramos el dataset procesado
    archivo_esperado = (
        "rutasegura-mx/processed/"
        "accidentes_puebla_2021_2025.csv"
    )

    if archivo_esperado in archivos:
        print("✅ Dataset procesado encontrado en S3")
    else:
        print("⚠️ No se encontró el dataset procesado")

    print("\nArchivos encontrados en esta consulta:")
    for archivo in archivos:
        print("-", archivo)

    print("\n✅ Consulta a S3 terminada")

except ProfileNotFound:
    print(
        "❌ No se encontró el perfil rutasegura-lab. "
        "Revisa el archivo de credenciales."
    )

except (BotoCoreError, ClientError) as error:
    print("❌ Error al conectar con AWS S3")
    print("Tipo de error:", type(error).__name__)
    print(
        "Revisa que AWS Academy esté activo y "
        "que las credenciales temporales sigan vigentes."
    )
