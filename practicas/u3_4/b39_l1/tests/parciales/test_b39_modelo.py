from practicas.u3_4.b39_l1.cadena_b39 import ModeloSimulado, SIN_INFORMACION


def test_responde_con_primera_linea():
    assert ModeloSimulado().generar("Contexto:\n- A\n- B\nPregunta: q") == "A"


def test_sin_contexto():
    assert ModeloSimulado().generar("Contexto:\n\nPregunta: q") == SIN_INFORMACION


def test_contrato():
    assert isinstance(ModeloSimulado().generar("Contexto:\n- A\nPregunta: q"), str)
