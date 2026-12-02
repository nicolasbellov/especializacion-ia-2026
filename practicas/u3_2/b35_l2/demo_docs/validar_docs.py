"""Pruebas complementarias de contratos OpenAPI via TestClient ASGI."""
import unittest

from fastapi.testclient import TestClient
import main_v1
import main_v2
import main_v3


def esquema(modulo):
    with TestClient(modulo.app) as cliente:
        r = cliente.get("/openapi.json")
        r.raise_for_status()
        return r.json()


def operacion(spec):
    return spec["paths"]["/consultas"]["post"]


def entrada(op):
    return op["requestBody"]["content"]["application/json"]["schema"]


def salida(op):
    return op["responses"]["200"]["content"]["application/json"]["schema"]


class PruebasDocs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v1, cls.v2, cls.v3 = (
            esquema(modulo) for modulo in (main_v1, main_v2, main_v3)
        )

    def test_01_v1_contrato_generico(self):
        op = operacion(self.v1)
        self.assertEqual(entrada(op)["type"], "object")
        self.assertIs(entrada(op)["additionalProperties"], True)
        self.assertEqual(salida(op), {})
        self.assertIsNone(op.get("description"))

    def test_02_v2_referencias(self):
        op = operacion(self.v2)
        self.assertEqual(entrada(op)["$ref"], "#/components/schemas/Consulta")
        self.assertEqual(salida(op)["$ref"], "#/components/schemas/Respuesta")

    def test_03_v2_tipos_y_obligatoriedad(self):
        modelos = self.v2["components"]["schemas"]
        consulta, respuesta = modelos["Consulta"], modelos["Respuesta"]
        self.assertEqual(consulta["required"], ["pregunta"])
        self.assertEqual(consulta["properties"]["pregunta"]["type"], "string")
        self.assertEqual(set(respuesta["required"]), {"respuesta", "fuentes"})
        fuentes = respuesta["properties"]["fuentes"]
        self.assertEqual(fuentes["type"], "array")
        self.assertEqual(fuentes["items"]["type"], "string")

    def test_04_v3_metadatos_operacion(self):
        op = operacion(self.v3)
        self.assertEqual(op["summary"], "Consultar el manual")
        self.assertEqual(op["tags"], ["consultas"])
        self.assertIn("lista de fuentes va vacia", op["description"])
        self.assertEqual(self.v3["info"]["description"],
                         "Responde preguntas sobre devoluciones y envios.")

    def test_05_v3_metadatos_campos(self):
        modelos = self.v3["components"]["schemas"]
        campo = modelos["Consulta"]["properties"]["pregunta"]
        self.assertEqual(campo["description"], "Pregunta del usuario, en lenguaje natural.")
        self.assertEqual(campo["examples"], ["Cual es el plazo para devolver un producto?"])
        self.assertIn("vacia si no hay", modelos["Respuesta"]["properties"]["fuentes"]["description"])
        self.assertEqual(modelos["Consulta"]["required"], ["pregunta"])

    def test_06_v3_conserva_referencias(self):
        self.assertEqual(entrada(operacion(self.v3)), entrada(operacion(self.v2)))
        self.assertEqual(salida(operacion(self.v3)), salida(operacion(self.v2)))

    def test_07_equivalencia_funcional(self):
        casos = [
            ("Cual es el plazo para devolver?", {
                "respuesta": "Tienes 30 dias desde la compra para devolver.",
                "fuentes": ["manual.pdf"]}),
            ("Venden gift cards?", {
                "respuesta": "No encuentro esa informacion en el manual.",
                "fuentes": []}),
        ]
        for modulo in (main_v1, main_v2, main_v3):
            with TestClient(modulo.app) as cliente:
                for pregunta, esperado in casos:
                    with self.subTest(version=modulo.__name__, pregunta=pregunta):
                        r = cliente.post("/consultas", json={"pregunta": pregunta})
                        self.assertEqual(r.status_code, 200)
                        self.assertEqual(r.json(), esperado)

    def test_08_v1_error_servidor(self):
        with TestClient(main_v1.app, raise_server_exceptions=False) as cliente:
            r = cliente.post("/consultas", json={"texto": "hola"})
        self.assertEqual(r.status_code, 500)
        self.assertEqual(r.text, "Internal Server Error")

    def test_09_v2_y_v3_rechazan_campo_ausente(self):
        for modulo in (main_v2, main_v3):
            with self.subTest(version=modulo.__name__):
                with TestClient(modulo.app, raise_server_exceptions=False) as cliente:
                    r = cliente.post("/consultas", json={"texto": "hola"})
                self.assertEqual(r.status_code, 422)
                self.assertTrue(any(e["type"] == "missing" and e["loc"] == ["body", "pregunta"]
                                    for e in r.json()["detail"]))

    def test_10_v3_vistas_documentacion(self):
        with TestClient(main_v3.app) as cliente:
            for ruta, marca in (("/docs", "swagger"), ("/redoc", "redoc")):
                with self.subTest(ruta=ruta):
                    r = cliente.get(ruta)
                    self.assertEqual(r.status_code, 200)
                    self.assertIn("text/html", r.headers["content-type"])
                    self.assertIn(marca, r.text.lower())


if __name__ == "__main__":
    unittest.main(verbosity=2)
