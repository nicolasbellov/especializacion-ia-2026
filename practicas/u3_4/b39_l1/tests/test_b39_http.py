"""Tres casos HTTP didácticos; NO son la matriz real de Booking Core AI."""
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel
from practicas.u3_4.b39_l1.cadena_b39 import ejecutar

app = FastAPI()


class Consulta(BaseModel):
    pregunta: str


class Respuesta(BaseModel):
    respuesta: str
    fuentes: list[str]


@app.get("/salud")
def salud():
    return {"estado": "ok"}


@app.post("/consultas", response_model=Respuesta)
def consultas(entrada: Consulta):
    texto, fuentes = ejecutar(entrada.pregunta)
    return {"respuesta": texto, "fuentes": fuentes}


def test_consulta_con_fuente():
    # Oráculo intencionalmente débil, para reproducir el punto de la lección.
    with TestClient(app, raise_server_exceptions=False) as cliente:
        r = cliente.post("/consultas", json={"pregunta": "devolver"})
    assert r.status_code == 200
    assert "manual.pdf" in r.text


def test_consulta_sin_fuente():
    with TestClient(app, raise_server_exceptions=False) as cliente:
        r = cliente.post("/consultas", json={"pregunta": "gift cards"})
    assert r.status_code == 200
    assert r.json()["fuentes"] == []


def test_salud():
    with TestClient(app) as cliente:
        assert cliente.get("/salud").json() == {"estado": "ok"}
