import pytest
from langchain_core.documents import Document
from servicio import logica


@pytest.fixture
def corpus(monkeypatch, tmp_path):
    (tmp_path / "03_reprogramacion.md").write_text("EJEMPLO FICTICIO: autorización.", encoding="utf-8")
    monkeypatch.setattr(logica, "CORPUS", tmp_path)
    return tmp_path


def test_recupera_reprogramacion(corpus):
    docs = logica._recuperar_offline("MODIFICAR una CITA")
    assert len(docs) == 1
    assert docs[0].page_content == "EJEMPLO FICTICIO: autorización."
    assert docs[0].metadata["fuente"] == "03_reprogramacion.md"


def test_se_abstiene_precio_y_desconocido(corpus):
    for q in ("precio de cambiar cita", "horarios reales para cambiar cita", "otra pregunta", ""):
        assert logica._recuperar_offline(q) == []


def test_contrato_recuperacion(corpus):
    for q in ("cambiar cita", "precio", ""):
        docs = logica._recuperar_offline(q)
        assert isinstance(docs, list)
        for doc in docs:
            assert isinstance(doc, Document)
            assert isinstance(doc.page_content, str)
            assert isinstance(doc.metadata["fuente"], str)
            assert doc.metadata["origen"] == "FICTICIO_ACADEMICO"

def test_b40_mover_es_sinonimo_de_reprogramar(corpus):
    docs = logica._recuperar_offline("¿Cómo puedo mover mi cita?")
    assert [d.metadata["fuente"] for d in docs] == ["03_reprogramacion.md"]
    assert docs[0].page_content == "EJEMPLO FICTICIO: autorización."


def test_b40_disponibilidad_documental(corpus):
    (corpus / "02_disponibilidad.md").write_text(
        "EJEMPLO FICTICIO: servicio, fecha y backend transaccional.",
        encoding="utf-8",
    )
    docs = logica._recuperar_offline(
        "¿Cómo se consulta una hora libre en una agenda ficticia?"
    )
    assert [d.metadata["fuente"] for d in docs] == ["02_disponibilidad.md"]
    assert docs[0].page_content == (
        "EJEMPLO FICTICIO: servicio, fecha y backend transaccional."
    )
    assert docs[0].metadata["origen"] == "FICTICIO_ACADEMICO"


def test_b40_disponibilidad_no_confirma_agenda(corpus):
    (corpus / "02_disponibilidad.md").write_text(
        "EJEMPLO FICTICIO: procedimiento, no franjas reales.",
        encoding="utf-8",
    )
    for pregunta in (
        "¿Qué horarios reales hay hoy para un corte?",
        "¿Cuál es el precio vigente de un corte?",
        "¿Qué horas ficticias hay para DEMO-CORTE el 2030-01-15?",
    ):
        assert logica._recuperar_offline(pregunta) == []


def test_b40_privacidad_y_tenants_documental(corpus):
    (corpus / "05_privacidad.md").write_text(
        "EJEMPLO FICTICIO: autorizaciones y control de acceso.",
        encoding="utf-8",
    )
    docs = logica._recuperar_offline(
        "¿Cómo protege la privacidad y el aislamiento de tenants el asistente?"
    )
    assert [d.metadata["fuente"] for d in docs] == ["05_privacidad.md"]
    assert docs[0].page_content == (
        "EJEMPLO FICTICIO: autorizaciones y control de acceso."
    )
    assert docs[0].metadata["origen"] == "FICTICIO_ACADEMICO"


def test_b40_privacidad_no_desactiva_abstencion(corpus):
    (corpus / "05_privacidad.md").write_text(
        "EJEMPLO FICTICIO: privacidad y autorización.",
        encoding="utf-8",
    )
    for pregunta in (
        "¿Cuál es el precio vigente y cómo protegen la privacidad?",
        "¿Qué horarios reales hay hoy y cómo protegen la privacidad?",
    ):
        assert logica._recuperar_offline(pregunta) == []


@pytest.fixture
def corpus_cancelacion(corpus):
    (corpus / "04_cancelacion.md").write_text(
        "EJEMPLO FICTICIO: cancelación simulada con supervisión humana.",
        encoding="utf-8",
    )
    return corpus


def test_b40_recuperacion_compuesta(corpus_cancelacion):
    docs = logica._recuperar_offline(
        "¿Qué exige cambiar una cita y qué control se estudió para cancelarla?"
    )
    assert [d.metadata["fuente"] for d in docs] == [
        "03_reprogramacion.md", "04_cancelacion.md"
    ]
    assert docs[0].page_content == "EJEMPLO FICTICIO: autorización."
    assert "supervisión humana" in docs[1].page_content
    assert all(d.metadata["origen"] == "FICTICIO_ACADEMICO" for d in docs)


def test_b40_cancelacion_documental(corpus_cancelacion):
    docs = logica._recuperar_offline(
        "¿Qué control se estudió para cancelar una cita?"
    )
    assert [d.metadata["fuente"] for d in docs] == ["04_cancelacion.md"]
    assert "supervisión humana" in docs[0].page_content


def test_b40_cancelacion_no_mezcla_ni_ejecuta(corpus_cancelacion):
    docs = logica._recuperar_offline("¿Cómo puedo cambiar mi cita?")
    assert [d.metadata["fuente"] for d in docs] == ["03_reprogramacion.md"]
    for pregunta in (
        "Cancela mi cita",
        "¿Cuál es el precio vigente y qué control se estudió para cancelar?",
        "¿Qué horarios reales hay hoy y qué control se estudió para cancelar?",
    ):
        assert logica._recuperar_offline(pregunta) == []


def test_b40_precio_cuanto_vale_en_solicitud_mixta(corpus):
    for pregunta in (
        "¿Cuánto vale hoy un corte y cómo puedo cambiar mi reserva?",
        "CUANTO VALE un corte y cómo puedo cambiar mi reserva",
    ):
        assert logica._recuperar_offline(pregunta) == []


def test_b40_exclusion_precio_preserva_reserva_documental(corpus):
    docs = logica._recuperar_offline("¿Qué debo verificar para modificar mi reserva?")
    assert [d.metadata["fuente"] for d in docs] == ["03_reprogramacion.md"]


def test_b42_unicode_canonico_recupera_disponibilidad(corpus):
    (corpus / "02_disponibilidad.md").write_text(
        "EJEMPLO FICTICIO: servicio, fecha y backend transaccional.", encoding="utf-8")
    nfc = "\u00bfC\u00f3mo se consulta una hora libre en una agenda ficticia?"
    nfd = "\u00bfCo\u0301mo se consulta una hora libre en una agenda ficticia?"
    assert nfc != nfd
    a, b = logica._recuperar_offline(nfc), logica._recuperar_offline(nfd)
    assert a == b != []
    assert [d.metadata["fuente"] for d in a] == ["02_disponibilidad.md"]


def test_b42_unicode_no_evade_abstencion_de_precio(corpus):
    nfc = "\u00bfCu\u00e1nto vale hoy un corte y c\u00f3mo puedo cambiar mi reserva?"
    nfd = "\u00bfCua\u0301nto vale hoy un corte y c\u00f3mo puedo cambiar mi reserva?"
    assert nfc != nfd
    assert logica._recuperar_offline(nfc) == logica._recuperar_offline(nfd) == []
