import logging
import pytest
from langchain_core.messages import AIMessage
from logging_rag import registrar_consumo


def test_tokens_observados():
    msg = AIMessage(content="demo", usage_metadata={"input_tokens": 10, "output_tokens": 5, "total_tokens": 15})
    r = registrar_consumo(msg, logging.Logger("b39"), simulado=True)
    assert (r["input_tokens"], r["output_tokens"], r["total_tokens"]) == (10, 5, 15)
    assert r["consumo_disponible"] is True and r["simulado"] is True


def test_sin_metadata_y_tipo_invalido():
    log = logging.Logger("b39")
    r = registrar_consumo(AIMessage(content="demo"), log)
    assert r["total_tokens"] is None and r["consumo_disponible"] is False
    with pytest.raises(TypeError):
        registrar_consumo("texto", log)


def test_contrato_consumo():
    for uso in (None, {"input_tokens": 1, "output_tokens": 2, "total_tokens": 3}):
        r = registrar_consumo(AIMessage(content="dato", usage_metadata=uso), logging.Logger("b39"))
        assert set(r) == {"evento", "input_tokens", "output_tokens", "total_tokens", "consumo_disponible", "simulado"}
        assert isinstance(r["evento"], str)
        assert all(r[k] is None or type(r[k]) is int for k in ("input_tokens", "output_tokens", "total_tokens"))
        assert type(r["consumo_disponible"]) is bool and type(r["simulado"]) is bool
