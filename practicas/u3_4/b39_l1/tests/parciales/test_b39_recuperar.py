from practicas.u3_4.b39_l1.cadena_b39 import recuperar


def test_devolucion():
    assert [f["texto"] for f in recuperar("Cual es el plazo para devolver?")] == [
        "Tienes 30 dias desde la compra para devolver."]


def test_envio():
    assert [f["texto"] for f in recuperar("Cuanto tarda el envio?")] == [
        "Los envios tardan 5 dias habiles."]


def test_fuera_del_manual():
    assert recuperar("Venden gift cards?") == []


def test_mayusculas():
    assert recuperar("DEVOLVER") == recuperar("devolver")


def test_contrato():
    for pregunta in ("devolver", "envio", "devolver el envio"):
        for fragmento in recuperar(pregunta):
            assert set(fragmento) == {"fuente", "texto"}
            assert all(isinstance(v, str) for v in fragmento.values())
