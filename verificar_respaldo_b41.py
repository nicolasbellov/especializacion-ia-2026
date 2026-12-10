"""Laboratorio B41/L2: tres configuraciones, restauración en finally."""
import os
import subprocess
import sys
from pathlib import Path
import httpx2
import registrar_ejecucion as re
import verificar_ejecucion as ve
import ejecutar_escenarios as ee
from escenarios import ESCENARIOS_ENTREGA, CA12

RAIZ = Path(__file__).resolve().parent
DC = re.DC
DCR = [*DC, "-f", "compose.b41-respaldo.yaml"]


def exigir(ok, mensaje):
    if not ok:
        raise RuntimeError(mensaje)


def compose(dc, args, permiso="0", esperado=0):
    env = dict(os.environ, PERMITIR_RESPALDO=permiso)
    r = subprocess.run([*dc, *args], cwd=RAIZ, env=env, timeout=600)
    exigir((r.returncode == 0) == (esperado == 0),
           "Resultado Compose inesperado")
    return r.returncode


def salud(activo, estado):
    with httpx2.Client(base_url=ee.DESTINOS["api"][0], timeout=5, trust_env=False) as c:
        r = c.get("/salud")
        d = r.json()
    exigir(r.status_code == estado and d.get("modelo_activo") == activo
           and d.get("modelo") == "sin clave", "Salud inesperada")
    print(f"SALUD: HTTP {estado}; modelo_activo={activo}", flush=True)


def medir(destino, modo, n):
    casos = ee.escenarios_respaldo(ESCENARIOS_ENTREGA) if modo == "respaldo" else ESCENARIOS_ENTREGA
    r = ee.correr(destino, casos)
    ee.imprimir(r, destino)
    exigir(sum(not x["motivos"] for x in r) == n, "Cantidad inesperada")
    if n == 2:
        exigir(all(x["estado"] == (422 if e["estado"] == 422 else 503)
                   for e, x in zip(casos, r)), "HTTP inesperado sin permiso")
        with httpx2.Client(base_url=ee.DESTINOS[destino][0], timeout=5, trust_env=False) as c:
            respuesta = ee.enviar(c, casos[0]["pregunta"], destino)
        exigir(respuesta.status_code == 503 and respuesta.json().get("codigo") == "modelo_no_disponible",
               "Error 503 sin contrato")
    else:
        control = ee.escenarios_respaldo([CA12]) if modo == "respaldo" else [CA12]
        exigir(not ee.correr(destino, control)[0]["motivos"], "CA-12 no aprobado")
    return r


def ejecutar():
    exigir(Path.cwd() == RAIZ, "Ejecutar desde raíz")
    subprocess.run(["git", "diff", "--quiet", "HEAD", "--"], cwd=RAIZ, check=True)
    print("\n=== NORMAL: CONSTRUIR UNA VEZ ===", flush=True)
    compose(DC, ["up", "-d", "--build", "--wait", "--wait-timeout", "120"])
    salud("simulado", 200)
    original = medir("interfaz", "offline", 15)
    try:
        print("\n=== REAL SIN PERMISO ===", flush=True)
        # No recrear la interfaz al provocar el estado no saludable de la API.
        compose(DCR, ["up", "-d", "--no-deps", "--wait", "--wait-timeout", "90", "api"], esperado=1)
        compose(DCR, ["ps"])
        salud("ninguno", 503)
        medir("api", "offline", 2)
        medir("interfaz", "offline", 2)
        print("\n=== REAL CON RESPALDO EXPLICITO ===", flush=True)
        compose(DCR, ["up", "-d", "--wait", "--wait-timeout", "120"], permiso="1")
        salud("respaldo", 200)
        a = medir("api", "respaldo", 15)
        b = medir("interfaz", "respaldo", 15)
        exigir(ee.firma(a) == ee.firma(b), "Caminos no equivalentes")
        print("\n=== REGISTRO DE RESPALDO Y SUITE GLOBAL ===", flush=True)
        exigir(re.main() == 0, "No se generó registro")
        previo = re.REGISTRO.read_bytes().decode("utf-8")
        antes, zona, manual = re.separar(previo)
        exigir("| Modelo | respaldo |" in zona and "3 omitidos." in zona
               and "15 de 15 cumplidos" in zona and "CA-12 adicional: pasa" in zona,
               "Registro no acredita respaldo")
        # Cambio manual explícito, no generado por la zona automática.
        limite = "Esta ejecución no acredita Gemini real,"
        exigir(manual.count(limite) == 1, "Revisar sección manual antes de actualizar")
        manual = manual.replace(limite, "Las 15 comprobaciones se ejecutaron con la cadena de respaldo autorizada; no acreditan el modelo real. " + limite, 1)
        re.guardar(re.REGISTRO, antes + re.INICIO + zona + re.FIN + manual)
        print("Registro de respaldo guardado; revisar y confirmar explícitamente.", flush=True)
    finally:
        print("\n=== RESTAURAR NORMAL ===", flush=True)
        compose(DC, ["up", "-d", "--wait", "--wait-timeout", "120"])
        salud("simulado", 200)
    despues = medir("interfaz", "offline", 15)
    exigir(ee.firma(original) == ee.firma(despues), "Firma normal cambió")
    print("\n=== REGISTRO FINAL ===\n" + re.REGISTRO.read_bytes().decode("utf-8"), flush=True)
    print("B41/L2: respaldo explícito probado; normal restaurado; registro conserva evidencia del respaldo.", flush=True)


if __name__ == "__main__":
    try:
        ejecutar()
    except (RuntimeError, OSError, ValueError, subprocess.SubprocessError, httpx2.HTTPError) as error:
        print("B41/L2 NO ACREDITADA:", type(error).__name__, flush=True)
        sys.exit(1)
