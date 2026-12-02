"""Regresion complementaria B35/L1: HTTP real en loopback, sin Gemini."""
import json
from pathlib import Path
import socket
import subprocess
import sys
import time
import unittest
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class PruebasHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            puerto = s.getsockname()[1]
        cls.base = f"http://127.0.0.1:{puerto}"
        proceso = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "main:app", "--host",
             "127.0.0.1", "--port", str(puerto)],
            cwd=Path(__file__).resolve().parent,
        )

        def detener():
            if proceso.poll() is None:
                proceso.terminate()
                try:
                    proceso.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proceso.kill()
                    proceso.wait(timeout=5)

        cls.addClassCleanup(detener)
        limite = time.monotonic() + 20
        while time.monotonic() < limite:
            if proceso.poll() is not None:
                raise RuntimeError("Uvicorn termino antes de iniciar")
            try:
                with urlopen(cls.base + "/salud", timeout=1) as r:
                    if r.status == 200:
                        return
            except (URLError, TimeoutError):
                time.sleep(0.2)
        raise RuntimeError("Uvicorn no respondio a /salud")

    def pedir(self, ruta, datos=None):
        cuerpo = None if datos is None else json.dumps(datos).encode("utf-8")
        req = Request(self.base + ruta, data=cuerpo,
                      headers={"Content-Type": "application/json"} if cuerpo is not None else {})
        try:
            respuesta = urlopen(req, timeout=5)
        except HTTPError as error:
            respuesta = error
        with respuesta as r:
            return r.status, r.headers.get_content_type(), r.read()

    def comprobar(self, ruta, esperado, datos=None, codigo=200):
        estado, tipo, cuerpo = self.pedir(ruta, datos)
        self.assertEqual(estado, codigo)
        self.assertEqual(tipo, "application/json")
        self.assertEqual(json.loads(cuerpo), esperado)

    def test_01_salud(self):
        self.comprobar("/salud", {"estado": "ok"})

    def test_02_envio(self):
        self.comprobar("/envios/PED-1001", {
            "pedido_id": "PED-1001", "estado": "en transito, llega en 2 dias habiles"})

    def test_03_detalle(self):
        self.comprobar("/envios/PED-1001?detalle=true", {
            "pedido_id": "PED-1001", "estado": "en transito, llega en 2 dias habiles",
            "simulado": True})

    def test_04_desconocido_provisional(self):
        self.comprobar("/envios/PED-9999", {
            "pedido_id": "PED-9999", "estado": "sin informacion"})

    def test_05_consulta_con_fuentes(self):
        self.comprobar("/consultas", {
            "respuesta": "Tienes 30 dias desde la compra para devolver.",
            "fuentes": ["manual.pdf"]}, {"pregunta": "Cual es el plazo para devolver?"})

    def test_06_consulta_sin_fuentes(self):
        self.comprobar("/consultas", {
            "respuesta": "No encuentro esa informacion en el manual.",
            "fuentes": []}, {"pregunta": "Venden gift cards?"})

    def test_07_metodo_incorrecto(self):
        self.comprobar("/consultas", {"detail": "Method Not Allowed"}, codigo=405)

    def test_08_ruta_inexistente(self):
        self.comprobar("/no-existe", {"detail": "Not Found"}, codigo=404)

    def test_09_campo_faltante(self):
        estado, tipo, cuerpo = self.pedir("/consultas", {})
        self.assertEqual(estado, 422)
        self.assertEqual(tipo, "application/json")
        self.assertTrue(any(e["loc"] == ["body", "pregunta"]
                            for e in json.loads(cuerpo)["detail"]))

    def test_10_docs(self):
        estado, tipo, cuerpo = self.pedir("/docs")
        self.assertEqual((estado, tipo), (200, "text/html"))
        self.assertIn(b"swagger", cuerpo.lower())


if __name__ == "__main__":
    unittest.main(verbosity=2)
