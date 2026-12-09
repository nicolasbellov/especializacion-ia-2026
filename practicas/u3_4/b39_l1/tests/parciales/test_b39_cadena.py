from practicas.u3_4.b39_l1.cadena_b39 import construir_prompt, ejecutar, recuperar


class ModeloEspia:
    def __init__(self):
        self.prompts = []

    def generar(self, prompt):
        self.prompts.append(prompt)
        return "respuesta fija"


def test_par_recuperar_prompt():
    pregunta = "Cual es el plazo para devolver?"
    assert "Tienes 30 dias desde la compra" in construir_prompt(pregunta, recuperar(pregunta))


def test_cadena_con_espia():
    espia = ModeloEspia()
    ejecutar("Cuanto tarda el envio?", modelo=espia)
    assert len(espia.prompts) == 1
    assert "Los envios tardan 5 dias habiles." in espia.prompts[0]


def test_cadena_completa():
    assert ejecutar("Cual es el plazo para devolver?") == (
        "Tienes 30 dias desde la compra para devolver.", ["manual.pdf"])
