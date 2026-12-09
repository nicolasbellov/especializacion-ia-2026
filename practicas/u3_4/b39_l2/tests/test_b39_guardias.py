import pytest

from practicas.u3_4.b39_l2.cadena_guardada import ejecutar
from practicas.u3_4.b39_l2.contratos import ContratoIncumplido, Fragmento, exigir


def test_fragmento_correcto():
    exigir(list[Fragmento], [{"fuente": "manual.pdf", "texto": "Hola."}], "recuperar")


def test_nombre_incorrecto():
    with pytest.raises(ContratoIncumplido) as error:
        exigir(list[Fragmento], [{"fuente": "manual.pdf", "contenido": "Hola."}], "recuperar")
    mensaje = str(error.value)
    assert mensaje.startswith("recuperar no cumple su contrato")
    assert "0.texto: Field required" in mensaje
    assert "0.contenido: Extra inputs are not permitted" in mensaje


def test_no_filtra_valor():
    with pytest.raises(ContratoIncumplido) as error:
        exigir(list[Fragmento], [{"fuente": "manual.pdf", "contenido": "SECRETO"}], "recuperar")
    assert "SECRETO" not in str(error.value)


def test_cadena_rechaza_recuperador():
    with pytest.raises(ContratoIncumplido, match="recuperar"):
        ejecutar("devolver", recuperador=lambda _: [{"contenido": "x"}])


def test_cadena_rechaza_modelo():
    class ModeloObjeto:
        def generar(self, prompt):
            return {"respuesta": "Tienes 30 dias."}
    with pytest.raises(ContratoIncumplido, match="generar"):
        ejecutar("devolver", modelo=ModeloObjeto())


def test_no_filtra_clave_arbitraria():
    with pytest.raises(ContratoIncumplido) as error:
        exigir(list[Fragmento], [{"fuente": "a", "texto": "b", "SECRETO_CLAVE": "c"}], "recuperar")
    assert "SECRETO_CLAVE" not in str(error.value)
    assert "campo_no_declarado" in str(error.value)


def test_lista_estricta():
    with pytest.raises(ContratoIncumplido, match="recuperar"):
        exigir(list[Fragmento], ({"fuente": "a", "texto": "b"},), "recuperar")


def test_cadena_guardada_correcta():
    assert ejecutar("devolver") == ("Tienes 30 dias desde la compra para devolver.", ["manual.pdf"])
    assert ejecutar("gift cards")[1] == []


def test_d5_sin_y_con_guardia():
    with pytest.raises(KeyError, match="texto"):
        ejecutar("devolver", modo="defecto")
    with pytest.raises(ContratoIncumplido, match="recuperar"):
        ejecutar("devolver", modo="guardia-defecto")
