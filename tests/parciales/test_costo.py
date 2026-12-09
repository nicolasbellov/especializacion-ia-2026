from gate2.medicion import estimar_costo_generacion


def test_calculo_tarifa_ficticia():
    r = estimar_costo_generacion({"input_tokens": 1000, "output_tokens": 1000, "simulado": True})
    assert r["usd_estimado_chat"] == 0.0005
    assert r["tipo_tarifa"] == "FICTICIA_B28_NO_FACTURACION"
    assert r["incluye_embeddings"] is False


def test_uso_ausente_o_invalido():
    for uso in (None, {}, {"input_tokens": True, "output_tokens": 1}, {"input_tokens": -1, "output_tokens": 1}):
        assert estimar_costo_generacion(uso) is None


def test_contrato_costo():
    for uso in ({}, {"input_tokens": 0, "output_tokens": 0}, {"input_tokens": 2, "output_tokens": 3}):
        r = estimar_costo_generacion(uso)
        if r is not None:
            assert set(r) == {"usd_estimado_chat", "tipo_tarifa", "simulado", "incluye_embeddings"}
            assert isinstance(r["usd_estimado_chat"], float)
            assert isinstance(r["tipo_tarifa"], str)
            assert type(r["simulado"]) is bool and type(r["incluye_embeddings"]) is bool
