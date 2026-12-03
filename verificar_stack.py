"""B38/L2: verificador STK, offline y aislado de credenciales locales."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

import httpx2
from casos import CASOS, ejecutar_caso, salud_valida

RAIZ = Path(__file__).resolve().parent
API = "http://127.0.0.1:8000"
INTERFAZ = "http://127.0.0.1:8080"
SERVICIOS = {"api", "interfaz"}


class Verificador:
    def __init__(self, negativo=False):
        # --env-file explicito evita leer el .env autentico. El entorno
        # de la terminal tiene precedencia: se elimina la clave del hijo.
        self.env = os.environ.copy()
        for nombre in list(self.env):
            if nombre.upper() in {"GEMINI_API_KEY", "ENTORNO", "BOOKING_CORE_API_URL"} or nombre.upper().startswith("COMPOSE_"):
                self.env.pop(nombre, None)
        if negativo:
            self.env["BOOKING_CORE_API_URL"] = "http://localhost:8000"
        self.intento_arranque = False

    def compose(self, *args):
        r = subprocess.run(
            ["docker", "compose", "--env-file", ".env.example",
             "-f", "compose.yaml", "-p", "booking-core-ai", *args],
            cwd=RAIZ, env=self.env, capture_output=True, text=True,
            encoding="utf-8", errors="replace",
        )
        return r.returncode, r.stdout.strip()

    def configuracion_valida(self):
        codigo, _ = self.compose("config", "--quiet")
        if codigo:
            return False, "config invalida; revisar config --quiet sin imprimir valores"
        codigo, salida = self.compose("config", "--services")
        if codigo or set(salida.splitlines()) != SERVICIOS:
            return False, "se esperaban exactamente api e interfaz"
        codigo, salida = self.compose("ps", "-a", "-q")
        if codigo or salida:
            return False, "proyecto preexistente o Docker no disponible; no se toca"
        return True, "compose.yaml valido; proyecto sin contenedores previos"

    def arranca(self):
        self.intento_arranque = True
        codigo, _ = self.compose("up", "-d", "--build", "--wait", "--wait-timeout", "120")
        return codigo == 0, f"docker compose up --wait: exit {codigo}"

    def servicios_sanos(self):
        codigo, texto = self.compose("ps", "-a", "--format", "json")
        if codigo:
            return False, "no se pudo consultar estado"
        # Compatibilidad con versiones que devuelven JSON array o NDJSON.
        try:
            filas = json.loads(texto)
            if isinstance(filas, dict):
                filas = [filas]
        except ValueError:
            filas = [json.loads(linea) for linea in texto.splitlines() if linea.strip()]
        estados = {f["Service"]: f.get("Health") or f.get("State") for f in filas}
        ok = len(filas) == 2 and set(estados) == SERVICIOS and all(v == "healthy" for v in estados.values())
        return ok, f"servicios: {estados}"

    def api_responde(self):
        r = httpx2.get(API + "/salud", timeout=5, trust_env=False)
        ok = r.status_code == 200 and salud_valida(r.json())
        ok = ok and r.json()["entorno"] == "desarrollo" and r.json()["modelo"] == "sin clave"
        return ok, f"GET /salud HTTP {r.status_code}; contrato y configuracion offline"

    def interfaz_llega_a_api(self):
        with httpx2.Client(base_url=INTERFAZ, timeout=15, trust_env=False) as cliente:
            pagina = cliente.get("/")
            salud = cliente.get("/salud")
            if pagina.status_code != 200 or salud.status_code != 200:
                return False, "pagina o salud de interfaz no disponible"
            # Reusar los oraculos originales, cambiando solo la ruta HTTP.
            # ejecutar_caso exige contrato completo y trace_id para /consulta;
            # el adaptador conserva ese oraculo y cambia solo el transporte.
            class Puente:
                def request(self, metodo, ruta, **kwargs):
                    return cliente.request(metodo, "/preguntar", **kwargs)
            resultados = [ejecutar_caso(Puente(), c) for c in CASOS if c["id"] in {"V-01", "I-02"}]
        ok = len(resultados) == 2 and all(r[0] for r in resultados)
        return ok, f"consulta fundamentada HTTP {resultados[0][1]}; invalida HTTP {resultados[1][1]}"

    def casos_pasan(self):
        with httpx2.Client(base_url=API, timeout=15, trust_env=False) as cliente:
            resultados = [ejecutar_caso(cliente, c) for c in CASOS]
        bien = sum(ok for ok, _, _ in resultados)
        return bien == len(CASOS), f"{bien} de {len(CASOS)} casos en la API"

    def baja_limpia(self):
        codigo, _ = self.compose("down")
        c2, restantes = self.compose("ps", "-a", "-q")
        return codigo == c2 == 0 and not restantes, "down y ps -a -q sin restos del proyecto"

    def ejecutar(self):
        pruebas = [
            ("STK-1", "compose.yaml valido", self.configuracion_valida),
            ("STK-2", "los servicios arrancan", self.arranca),
            ("STK-3", "todos los servicios sanos", self.servicios_sanos),
            ("STK-4", "la API responde", self.api_responde),
            ("STK-5", "la interfaz llega a la API", self.interfaz_llega_a_api),
            ("STK-6", "la tabla de casos pasa", self.casos_pasan),
            ("STK-7", "se apaga sin dejar restos", self.baja_limpia),
        ]
        cumplidas = 0
        baja_ok = False
        try:
            for i, (id_, descripcion, prueba) in enumerate(pruebas):
                try:
                    ok, evidencia = prueba()
                except (OSError, ValueError, KeyError, TypeError, httpx2.HTTPError, subprocess.SubprocessError) as error:
                    ok, evidencia = False, f"error: {type(error).__name__}"
                print(f"{'PASA ' if ok else 'FALLA'} {id_} {descripcion} -> {evidencia}")
                cumplidas += int(ok)
                if id_ == "STK-7":
                    baja_ok = ok
                if i <= 1 and not ok:
                    break
        finally:
            if self.intento_arranque and not baja_ok:
                try:
                    ok, _ = self.baja_limpia()
                    print("Limpieza de contingencia:", "OK" if ok else "FALLA; revisar proyecto")
                except OSError:
                    print("Limpieza de contingencia: Docker no disponible")
        print(f"\n{cumplidas} de {len(pruebas)} comprobaciones cumplidas")
        return cumplidas == len(pruebas)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Verifica stack academico offline y lo apaga.")
    parser.add_argument("--localhost-negativo", action="store_true",
                        help="Provoca error de red interno sin editar compose.yaml.")
    args = parser.parse_args()
    sys.exit(0 if Verificador(args.localhost_negativo).ejecutar() else 1)
