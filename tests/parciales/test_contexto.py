from langchain_core.documents import Document
from citas_demo import formatear_contexto


def test_numera_en_orden():
    docs = [Document(page_content="A", metadata={"fuente": "a.md"}),
            Document(page_content="B", metadata={"fuente": "b.md"})]
    assert formatear_contexto(docs) == ("[1] A\n\n[2] B", {1: "a.md", 2: "b.md"})


def test_vacio_y_fuente_ausente():
    assert formatear_contexto([]) == ("", {})
    assert formatear_contexto([Document(page_content="X")]) == ("[1] X", {1: "desconocida"})


def test_contrato_contexto():
    for docs in ([], [Document(page_content="texto", metadata={"fuente": "f.md"})]):
        salida = formatear_contexto(docs)
        assert isinstance(salida, tuple) and len(salida) == 2
        contexto, mapa = salida
        assert isinstance(contexto, str) and isinstance(mapa, dict)
        assert all(type(k) is int and isinstance(v, str) for k, v in mapa.items())
        assert len(mapa) == len(docs)
