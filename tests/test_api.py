
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_salud():
    respuesta = client.get("/salud")
    assert respuesta.status_code == 200
    assert respuesta.json()["status"] == "ok"


def test_municipios():
    respuesta = client.get("/municipios")
    assert respuesta.status_code == 200

    datos = respuesta.json()
    assert "municipios" in datos
    assert 114 in datos["municipios"]


def test_analisis_sin_parametros():
    respuesta = client.get("/analisis")
    assert respuesta.status_code == 422
