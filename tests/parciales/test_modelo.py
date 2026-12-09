import pytest
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from servicio_rag import generador_ensayo


def mensajes(contexto):
    return [SystemMessage(content="sistema"),
            HumanMessage(content="instrucción\n<contexto_recuperado>\n" + contexto + "\n</contexto_recuperado>\npregunta")]


def test_extrae_primera_fuente():
    r = generador_ensayo(mensajes("[2] dato A\n\n[3] dato B"))
    assert r.content == "Extracto del corpus ficticio: dato A [2]."


def test_sin_contexto_citado():
    with pytest.raises(ValueError, match="No hay fuente"):
        generador_ensayo(mensajes(""))


def test_contrato_generacion_simulada():
    for contexto in ("[1] A", "[8] B"):
        r = generador_ensayo(mensajes(contexto))
        assert isinstance(r, AIMessage)
        assert isinstance(r.content, str) and r.content
        assert isinstance(r.usage_metadata, dict)
        assert all(type(r.usage_metadata[k]) is int for k in ("input_tokens", "output_tokens", "total_tokens"))
