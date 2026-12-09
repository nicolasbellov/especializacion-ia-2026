from practicas.u3_4.b39_l1.cadena_b39 import empaquetar


def test_texto_y_fuentes():
    assert empaquetar("A", [{"fuente": "a", "texto": "x"}]) == ("A", ["a"])


def test_sin_repetir():
    fragmentos = [{"fuente": f, "texto": "x"} for f in ("a", "a", "b")]
    assert empaquetar("A", fragmentos) == ("A", ["a", "b"])


def test_sin_fragmentos():
    assert empaquetar("A", []) == ("A", [])


def test_contrato():
    texto, fuentes = empaquetar("A", [{"fuente": "a", "texto": "x"}])
    assert isinstance(texto, str)
    assert isinstance(fuentes, list)
    assert all(isinstance(f, str) for f in fuentes)
