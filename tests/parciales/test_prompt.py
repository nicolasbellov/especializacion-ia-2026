from langchain_core.messages import SystemMessage, HumanMessage
from gate2.servicio import construir_mensajes
from gate2.prompt import prompt_activo


def test_prompt_contiene_pregunta_y_contexto():
    mensajes = construir_mensajes("pregunta ABC", "[1] fragmento XYZ", {"texto": "instrucción"})
    assert mensajes[0].content == "instrucción"
    assert "\n<contexto_recuperado>\n[1] fragmento XYZ\n</contexto_recuperado>" in mensajes[1].content
    assert "Pregunta del usuario: pregunta ABC" in mensajes[1].content


def test_contexto_vacio():
    mensajes = construir_mensajes("q", "", {"texto": "sistema"})
    assert "\n<contexto_recuperado>\n\n</contexto_recuperado>" in mensajes[1].content


def test_version_activa():
    prompt = prompt_activo()
    assert prompt["version"] == "v3-gate2"
    assert "Cita cada afirmación" in prompt["texto"]


def test_contrato_mensajes():
    for contexto in ("", "[1] dato"):
        prompt = prompt_activo()
        assert all(isinstance(prompt[k], str) and prompt[k] for k in ("version", "texto", "huella"))
        mensajes = construir_mensajes("q", contexto, prompt)
        assert isinstance(mensajes, list) and len(mensajes) == 2
        assert isinstance(mensajes[0], SystemMessage) and isinstance(mensajes[1], HumanMessage)
        assert all(isinstance(m.content, str) for m in mensajes)


def test_b40_prompt_http_offline_activa_multifuente(monkeypatch):
    from gate2 import servicio as rag
    from servicio import logica
    from src.versionado_supervision_b32 import huella_prompt

    eventos = []
    monkeypatch.setattr(rag, "evento", lambda *a, **kw: eventos.append(kw))
    motor = logica._construir_motor("offline")
    generador_original = motor.generador
    sistemas = []

    def observar(mensajes):
        sistemas.append(mensajes[0].content)
        return generador_original(mensajes)

    motor.generador = observar
    resultado = motor.consultar(
        "¿Qué exige cambiar una cita y qué control se estudió para cancelarla?"
    )
    assert resultado.estado == rag.RESPONDIDA
    assert resultado.citas_utilizadas == (1, 2)
    assert resultado.fuentes == {
        1: "03_reprogramacion.md", 2: "04_cancelacion.md"
    }
    assert "identidad" in resultado.respuesta
    assert "supervisión humana" in resultado.respuesta
    base = prompt_activo()
    esperado = base["texto"] + "\nUsa todos los fragmentos pertinentes del contexto."
    assert sistemas == [esperado]
    registro = [e for e in eventos if e.get("evento") == "gate2_prompt"]
    assert len(registro) == 1
    assert registro[0]["version_prompt"] == "v4-b40-offline"
    assert registro[0]["huella_prompt"] == huella_prompt(esperado)


def test_b40_prompt_gate2_por_defecto_conserva_v3(monkeypatch):
    from langchain_core.documents import Document
    from langchain_core.messages import AIMessage
    from gate2 import servicio as rag
    from src.versionado_supervision_b32 import huella_prompt

    base = prompt_activo()
    assert base["version"] == "v3-gate2"
    assert base["huella"] == huella_prompt(base["texto"])
    assert "Usa todos los fragmentos pertinentes del contexto." not in base["texto"]
    doc = Document(page_content="EJEMPLO FICTICIO: procedimiento.",
                   metadata={"fuente": "control.md", "origen": "FICTICIO_ACADEMICO"})
    eventos, sistemas = [], []
    monkeypatch.setattr(rag, "evento", lambda *a, **kw: eventos.append(kw))

    def generador_local(mensajes):
        sistemas.append(mensajes[0].content)
        return AIMessage(content="Procedimiento ficticio [1].")

    for simulado in (False, True):
        motor = rag.ServicioRAG(lambda _: [doc], generador_local, simulado=simulado)
        assert motor.consultar("¿Cuál es el procedimiento?").estado == rag.RESPONDIDA
    assert sistemas == [base["texto"], base["texto"]]
    registros = [e for e in eventos if e.get("evento") == "gate2_prompt"]
    assert len(registros) == 2
    assert all(e["version_prompt"] == "v3-gate2" and
               e["huella_prompt"] == base["huella"] for e in registros)
