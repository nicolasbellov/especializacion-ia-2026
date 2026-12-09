import logging
from unittest.mock import Mock
import pytest
from langchain_core.documents import Document
from langchain_core.messages import AIMessage, SystemMessage, HumanMessage
from gate2 import servicio as rag


@pytest.fixture
def aislado(monkeypatch):
    doc = Document(page_content="dato ficticio", metadata={"fuente": "f.md"})
    monkeypatch.setattr(rag, "filtrar_documentos_sospechosos", lambda docs, log: (docs, []))
    monkeypatch.setattr(rag, "formatear_contexto", lambda docs: ("[1] dato", {1: "f.md"}))
    monkeypatch.setattr(rag, "prompt_activo", lambda: {"texto": "sistema", "version": "v", "huella": "h"})
    monkeypatch.setattr(rag, "construir_mensajes", lambda q, c, p: [SystemMessage(content="sistema"), HumanMessage(content=c)])
    monkeypatch.setattr(rag, "registrar_consumo", lambda *a, **k: {})
    monkeypatch.setattr(rag, "estimar_costo_generacion", lambda uso: None)
    monkeypatch.setattr(rag, "mapear_citas", lambda texto, fuentes: [(1, "f.md")] if texto == "dato [1]" else [])
    return doc


def motor(docs, modelo=None):
    return rag.ServicioRAG(lambda q: docs, modelo, logger=logging.Logger("b39"), simulado=True)


def test_responde_y_bloquea_citas(aislado):
    assert motor([aislado], lambda _: AIMessage(content="dato [1]")).consultar("q").estado == rag.RESPONDIDA
    r = motor([aislado], lambda _: AIMessage(content="sin cita")).consultar("q")
    assert r.estado == rag.REVISAR_CITAS and r.citas_utilizadas == ()


def test_sin_evidencia_no_invoca(aislado):
    modelo = Mock()
    r = motor([], modelo).consultar("q")
    assert r.estado == rag.SIN_EVIDENCIA
    modelo.assert_not_called()


def test_documento_descartado_bloquea(aislado, monkeypatch):
    monkeypatch.setattr(rag, "filtrar_documentos_sospechosos", lambda docs, log: (docs, [(docs[0], ["patron"])]))
    modelo = Mock(return_value=AIMessage(content="dato [1]"))
    r = motor([aislado], modelo).consultar("q")
    assert r.estado == rag.REQUIERE_REVISION and r.documentos_descartados == 1
    modelo.assert_not_called()


def test_contrato_resultado(aislado):
    for docs, modelo in (([], None), ([aislado], None), ([aislado], lambda _: AIMessage(content="dato [1]")), ([aislado], lambda _: AIMessage(content="sin cita"))):
        r = motor(docs, modelo).consultar("q")
        assert isinstance(r, rag.ResultadoGate2)
        assert all(isinstance(v, str) for v in (r.trace_id, r.estado, r.respuesta))
        assert isinstance(r.fuentes, dict) and isinstance(r.citas_utilizadas, tuple)
        assert all(type(n) is int and n in r.fuentes for n in r.citas_utilizadas)
        assert r.consumo is None or isinstance(r.consumo, dict)
        assert type(r.documentos_recuperados) is int and type(r.documentos_descartados) is int
        assert isinstance(r.latencia_ms, float) and type(r.simulado) is bool
    assert rag.trace_id_var.get() is None
