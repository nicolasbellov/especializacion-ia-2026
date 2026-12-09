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
