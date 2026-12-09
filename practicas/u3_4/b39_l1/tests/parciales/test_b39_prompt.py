from practicas.u3_4.b39_l1.cadena_b39 import construir_prompt


def test_pregunta_y_contexto():
    prompt = construir_prompt("Pregunta ficticia", [{"fuente": "a", "texto": "fragmento A"}])
    assert "Pregunta: Pregunta ficticia" in prompt
    assert "- fragmento A" in prompt


def test_varios_fragmentos():
    prompt = construir_prompt("q", [{"fuente": "a", "texto": "A"}, {"fuente": "b", "texto": "B"}])
    assert "Contexto:\n- A\n- B\nPregunta:" in prompt


def test_contexto_vacio():
    assert "Contexto:\n\nPregunta: q" in construir_prompt("q", [])


def test_contrato():
    assert isinstance(construir_prompt("q", []), str)
