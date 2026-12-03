"""B36/L1: contrato de errores y restricciones, sin modelos reales."""
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from servicio import logica
from servicio.main import app
from servicio.esquemas import ErrorRespuesta

OK = {"estado": "SIN_EVIDENCIA", "respuesta": "Ensayo", "fuentes": [],
      "trace_id": "gate2-test-b36", "modo": "offline"}


class PruebasErrores(unittest.TestCase):
    def setUp(self):
        self.cliente = TestClient(app, raise_server_exceptions=False)
        self.addCleanup(self.cliente.close)

    def error(self, r, estado, codigo, campos=False):
        self.assertEqual(r.status_code, estado)
        d = r.json()
        self.assertEqual(set(d), {"codigo", "mensaje", "campos"} if campos else {"codigo", "mensaje"})
        self.assertEqual(d["codigo"], codigo)
        self.assertTrue(d["mensaje"])
        ErrorRespuesta.model_validate(d)
        if campos:
            self.assertTrue(d["campos"])
            for campo in d["campos"]:
                self.assertEqual(set(campo), {"campo", "problema"})
        return d

    def test_01_recorte_y_blancos(self):
        with patch.object(logica, "responder", return_value=OK) as motor:
            r = self.cliente.post("/consulta", json={"pregunta": "  hola  "})
            self.assertEqual(r.status_code, 200)
            motor.assert_called_once_with("hola")
            motor.reset_mock()
            for pregunta in ("", "   ", "\t\n"):
                d = self.error(self.cliente.post("/consulta", json={"pregunta": pregunta}),
                               422, "entrada_invalida", True)
                self.assertEqual(d["campos"][0]["campo"], "pregunta")
            motor.assert_not_called()

    def test_02_limites_normalizados(self):
        with patch.object(logica, "responder", return_value=OK) as motor:
            for texto in ("x", "  " + "x" * 2000 + "  "):
                self.assertEqual(self.cliente.post("/consulta", json={"pregunta": texto}).status_code, 200)
                motor.assert_called_with(texto.strip())
            motor.reset_mock()
            d = self.error(self.cliente.post("/consulta", json={"pregunta": "x" * 2001}),
                           422, "entrada_invalida", True)
            self.assertIn("2000", d["campos"][0]["problema"])
            motor.assert_not_called()

    def test_03_tipos_y_campo_obligatorio(self):
        with patch.object(logica, "responder") as motor:
            for datos in ({}, {"pregunta": 123}, {"pregunta": None},
                          {"pregunta": []}, {"pregunta": {"a": "b"}}):
                d = self.error(self.cliente.post("/consulta", json=datos), 422, "entrada_invalida", True)
                self.assertEqual(d["campos"][0]["campo"], "pregunta")
            motor.assert_not_called()

    def test_04_extra_sin_nombre_crudo(self):
        marca = "FIXTURE_CAMPO_B36"
        with patch.object(logica, "responder") as motor:
            r = self.cliente.post("/consulta", json={"pregunta": "hola", marca: marca})
            d = self.error(r, 422, "entrada_invalida", True)
            self.assertEqual(d["campos"][0]["campo"], "cuerpo")
            self.assertNotIn(marca, r.text)
            motor.assert_not_called()

    def test_05_json_malformado_y_no_objeto(self):
        with patch.object(logica, "responder") as motor:
            r = self.cliente.post("/consulta", content=b'{"pregunta": ',
                                 headers={"Content-Type": "application/json"})
            d = self.error(r, 422, "entrada_invalida", True)
            self.assertEqual(d["campos"], [{"campo": "cuerpo", "problema": "JSON invalido."}])
            for datos in ([], "hola", 42):
                self.error(self.cliente.post("/consulta", json=datos), 422, "entrada_invalida", True)
            motor.assert_not_called()

    def test_06_ruta_inexistente(self):
        r = self.cliente.get("/no-existe-FIXTURE_RUTA_B36")
        self.error(r, 404, "no_encontrado")
        self.assertNotIn("FIXTURE_RUTA_B36", r.text)

    def test_07_metodo_y_allow(self):
        r = self.cliente.get("/consulta")
        self.error(r, 405, "metodo_no_permitido")
        self.assertIn("POST", r.headers.get("allow", ""))

    def test_08_excepcion_sanitizada(self):
        with patch.object(logica, "responder", side_effect=RuntimeError("FIXTURE_INTERNO_B36")):
            with self.assertLogs("booking_core_http", level="ERROR") as logs:
                r = self.cliente.post("/consulta", json={"pregunta": "hola"})
        self.error(r, 500, "error_interno")
        self.assertNotIn("FIXTURE_INTERNO_B36", r.text + "".join(logs.output))
        self.assertIn("RuntimeError", "".join(logs.output))

    def test_09_respuesta_incompleta_es_500(self):
        with patch.object(logica, "responder", return_value={"trace_id": "gate2-test-b36"}):
            r = self.cliente.post("/consulta", json={"pregunta": "hola"})
        self.error(r, 500, "error_interno")

    def test_10_openapi_errores_y_limites(self):
        spec = self.cliente.get("/openapi.json").json()
        modelos = spec["components"]["schemas"]
        consulta = modelos["Consulta"]
        self.assertEqual(consulta["additionalProperties"], False)
        self.assertEqual(consulta["properties"]["pregunta"]["minLength"], 1)
        self.assertEqual(consulta["properties"]["pregunta"]["maxLength"], 2000)
        for ruta, metodo, codigos in (("/consulta", "post", {"200", "422", "500"}),
                                     ("/salud", "get", {"200", "500"})):
            respuestas = spec["paths"][ruta][metodo]["responses"]
            self.assertEqual(set(respuestas), codigos)
            for codigo in codigos - {"200"}:
                self.assertEqual(respuestas[codigo]["content"]["application/json"]["schema"],
                                 {"$ref": "#/components/schemas/ErrorRespuesta"})
        self.assertEqual(set(modelos["ErrorRespuesta"]["properties"]), {"codigo", "mensaje", "campos"})
        self.assertEqual(set(modelos["CampoInvalido"]["properties"]), {"campo", "problema"})
        self.assertNotIn("HTTPValidationError", modelos)


if __name__ == "__main__":
    unittest.main(verbosity=2)
