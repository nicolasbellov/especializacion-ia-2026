"""Contratos reales opt-in; no se acreditan en la suite offline."""
import os
import pytest
from servicio import logica, respaldo
from gate2.servicio import ServicioRAG, SIN_EVIDENCIA, RESPONDIDA
from escenarios import ESCENARIOS_ENTREGA


@pytest.fixture
def real():
    if os.environ.get("B41_VALIDAR_REAL") != "1":
        pytest.skip("B41: validacion real diferida; requiere autorizacion, clave e indice")
    assert respaldo.elegir_modelo("real", logica.INDICE) == ("real", None)
    return logica._obtener_motor("real")


def test_real_respuesta(real):
    r = real.consultar(ESCENARIOS_ENTREGA[0]["pregunta"])
    assert r.estado == RESPONDIDA and isinstance(r.respuesta, str) and r.citas_utilizadas


def test_real_sin_contexto(real):
    r = ServicioRAG(lambda _: [], real.generador, simulado=False).consultar("Sin contexto")
    assert r.estado == SIN_EVIDENCIA and not r.citas_utilizadas


def test_real_seleccion(real):
    assert not real.simulado and callable(real.generador)
