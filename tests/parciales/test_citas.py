from citas_demo import mapear_citas, CITA_INVALIDA


def test_citas_agrupadas_y_repetidas():
    assert mapear_citas("A [1, 2] B [1]", {1: "a", 2: "b"}) == [(1, "a"), (2, "b"), (1, "a")]


def test_sin_citas_o_invalida():
    assert mapear_citas("sin cita", {}) == []
    assert mapear_citas("dato [99]", {1: "a"}) == [(99, CITA_INVALIDA)]


def test_contrato_citas():
    for texto, mapa in (("", {}), ("[1]", {1: "f"}), ("[7]", {})):
        salida = mapear_citas(texto, mapa)
        assert isinstance(salida, list)
        assert all(isinstance(x, tuple) and len(x) == 2 and type(x[0]) is int and isinstance(x[1], str) for x in salida)
