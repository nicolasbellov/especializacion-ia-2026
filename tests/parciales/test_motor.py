from unittest.mock import Mock
from servicio import logica


def test_reutiliza_motor_del_mismo_modo(monkeypatch):
    crear = Mock(side_effect=lambda modo: object())
    monkeypatch.setattr(logica, "_motores", {})
    monkeypatch.setattr(logica, "_construir_motor", crear)
    assert logica._obtener_motor("offline") is logica._obtener_motor("offline")
    crear.assert_called_once_with("offline")


def test_separa_modos(monkeypatch):
    monkeypatch.setattr(logica, "_motores", {})
    monkeypatch.setattr(logica, "_construir_motor", lambda modo: object())
    assert logica._obtener_motor("offline") is not logica._obtener_motor("real")


def test_contrato_cache(monkeypatch):
    monkeypatch.setattr(logica, "_motores", {})
    monkeypatch.setattr(logica, "_construir_motor", lambda modo: Mock())
    for modo in ("offline", "real"):
        assert callable(logica._obtener_motor(modo).consultar)
    assert set(logica._motores) == {"offline", "real"}
