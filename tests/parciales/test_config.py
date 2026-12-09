import pytest
from servicio import config, logica


def test_entorno_y_clave(monkeypatch):
    monkeypatch.setenv("ENTORNO", "produccion")
    monkeypatch.setenv("GEMINI_API_KEY", "clave-ficticia-b39")
    assert config.entorno() == "produccion"
    assert config.modelo_configurado() is True
    assert config.clave_modelo() == "clave-ficticia-b39"


def test_ausencia_y_vacio(monkeypatch):
    monkeypatch.delenv("ENTORNO", raising=False)
    assert config.entorno() == "desarrollo"
    for valor in (None, ""):
        if valor is None:
            monkeypatch.delenv("GEMINI_API_KEY", raising=False)
        else:
            monkeypatch.setenv("GEMINI_API_KEY", valor)
        assert config.modelo_configurado() is False
        with pytest.raises(config.ConfiguracionIncompleta, match="GEMINI_API_KEY"):
            config.clave_modelo()


def test_modo_y_entorno_invalidos(monkeypatch):
    monkeypatch.setenv("ENTORNO", "otro")
    with pytest.raises(config.ConfiguracionIncompleta):
        config.entorno()
    monkeypatch.delenv("BOOKING_CORE_MODO", raising=False)
    assert logica.modo_actual() == "offline"
    monkeypatch.setenv("BOOKING_CORE_MODO", "real")
    assert logica.modo_actual() == "real"
    monkeypatch.setenv("BOOKING_CORE_MODO", "otro")
    with pytest.raises(ValueError):
        logica.modo_actual()


def test_contrato_configuracion(monkeypatch):
    for entorno in ("desarrollo", "produccion"):
        monkeypatch.setenv("ENTORNO", entorno)
        assert isinstance(config.entorno(), str)
    for modo in ("offline", "real"):
        monkeypatch.setenv("BOOKING_CORE_MODO", modo)
        assert isinstance(logica.modo_actual(), str)
    monkeypatch.setenv("GEMINI_API_KEY", "secreto-ficticio")
    assert isinstance(config.clave_modelo(), str)
    assert type(config.modelo_configurado()) is bool
    monkeypatch.delenv("GEMINI_API_KEY")
    assert type(config.modelo_configurado()) is bool
    with pytest.raises(config.ConfiguracionIncompleta) as error:
        config.clave_modelo()
    assert "secreto-ficticio" not in str(error.value)
