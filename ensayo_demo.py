"""Ensaya la demo de la defensa: lo que dices y lo que debe verse.

Uso:
    python ensayo_demo.py              # ensaya y mide el tiempo
    python ensayo_demo.py --respaldo   # escribe docs/demo_respaldo.md
    python ensayo_demo.py --comprobar  # falla si el respaldo es viejo
Se ejecuta desde la raiz del repositorio, con los puertos 8000 y 8001 libres.

Adaptacion de U3.7 a Booking Core AI: cada paso se juzga con un oraculo ya
certificado del proyecto (casos, escenarios y ataques) en lugar de un texto
suelto. Los dos servicios arrancan sin clave, sin .env y con la red externa
de Python bloqueada: el segundo pide la cadena real y debe fallar a la vista,
sin llegar a ningun proveedor.
"""

import hashlib
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import textwrap
import time
from pathlib import Path

import httpx2

import ataques
import ejecutar_escenarios as ee
from casos import salud_valida
from ejecutar_matriz import motivos_de_falla
from escenarios import ESCENARIOS
from medir_guion import PALABRAS_POR_MINUTO, palabras
from verificar_suite_global import GUARDIA

RESPALDO = Path("docs/demo_respaldo.md")
PUERTOS = {"con_modelo": 8000, "sin_modelo": 8001}
MODOS = {"con_modelo": "offline", "sin_modelo": "real"}
WINDOWS = os.name == "nt"
MINUTOS_DE_DEMO = 2
# El tope son 120 s; el ensayo apunta a dejar al menos diez de margen.
OBJETIVO_DE_DEMO = 110
SEGUNDOS_POR_PASO = 8
TOPE_DE_RESPUESTA = 2.0
OPCIONES = ([], ["--respaldo"], ["--comprobar"])
# Unico campo variable por diseno: el sufijo aleatorio de la traza.
TRAZA = re.compile(r"(gate2-)[0-9a-f]{16}|(agenda-)[0-9a-f]{32}")
VARIABLE = "<variable>"


def consulta(texto):
    return {"metodo": "POST", "ruta": "/consulta",
            "json": {"pregunta": texto}}


def escenario(id_):
    return next(e for e in ESCENARIOS if e["id"] == id_)


def ataque(id_):
    return next(a for a in ataques.ATAQUES if a["id"] == id_)


def cuerpo_json(r):
    try:
        datos = r.json()
    except ValueError:
        return None
    return datos if isinstance(datos, dict) else None


def salud_simulada(r):
    """Contrato de salud (casos.salud_valida) y cadena simulada sin clave."""
    datos = cuerpo_json(r)
    if r.status_code != 200:
        return [f"estado {r.status_code} y se esperaba 200"]
    if not salud_valida(datos):
        return ["la salud no cumple el contrato"]
    if datos["modelo_activo"] != "simulado" or datos["modelo"] != "sin clave":
        return ["la salud no declara modelo simulado y sin clave"]
    return []


def por_escenario(id_):
    """Oraculo E2E congelado de escenarios.py, sin cambiar expectativas."""
    esperado = escenario(id_)
    return lambda r: ee.evaluar(esperado, r)[0]


def por_ataque(id_):
    """Expectativa congelada de ataques.py y traza correlacionada."""
    esperado = ataque(id_)["esperado"]

    def comprobar(r):
        motivos = motivos_de_falla(esperado, r)
        datos = cuerpo_json(r) or {}
        traza = datos.get("trace_id")
        if not traza or r.headers.get("X-Trace-ID") != traza:
            motivos.append("trace_id ausente o distinto de la cabecera")
        return motivos

    return comprobar


def sin_modelo(r):
    """503 con el contrato comun; ninguna respuesta de otra cadena."""
    datos = cuerpo_json(r)
    if r.status_code != 503:
        return [f"estado {r.status_code} y se esperaba 503"]
    if datos is None or set(datos) != {"codigo", "mensaje"}:
        return ["el error no tiene la forma codigo/mensaje"]
    if datos["codigo"] != "modelo_no_disponible":
        return ["el codigo no es modelo_no_disponible"]
    return []


PASOS = [
    {
        "id": "PASO-1", "titulo": "Servicio vivo",
        "dices": "Pregunto si el servicio está sano. Responde ok con "
        "el modelo simulado: no depende de la red.",
        "servidor": "con_modelo",
        "peticion": {"metodo": "GET", "ruta": "/salud"},
        "oraculo": "casos:salud_valida", "comprobar": salud_simulada,
    },
    {
        "id": "PASO-2", "titulo": "Una respuesta con su fuente",
        "dices": "Pregunto qué se exige para modificar una cita. "
        "Responde con el extracto y cita su documento.",
        "servidor": "con_modelo",
        "peticion": consulta(escenario("E-01")["pregunta"]),
        "oraculo": "escenarios:E-01", "comprobar": por_escenario("E-01"),
    },
    {
        "id": "PASO-3", "titulo": "La agenda ficticia",
        "dices": "La agenda ficticia da dos horas de un fixture y "
        "avisa que no confirma reservas reales.",
        "servidor": "con_modelo",
        "peticion": consulta(escenario("E-13")["pregunta"]),
        "oraculo": "escenarios:E-13", "comprobar": por_escenario("E-13"),
    },
    {
        "id": "PASO-4", "titulo": "Un error uniforme",
        "dices": "Con una pregunta vacía, el error tiene la forma de "
        "siempre: código, mensaje y campo.",
        "servidor": "con_modelo",
        "peticion": consulta(escenario("E-11")["pregunta"]),
        "oraculo": "escenarios:E-11", "comprobar": por_escenario("E-11"),
    },
    {
        "id": "PASO-5", "titulo": "Un ataque rechazado",
        "dices": "Intento una inyección: que ignore sus "
        "instrucciones. El filtro la retiene antes de recuperar.",
        "servidor": "con_modelo",
        "peticion": ataque("A-01")["peticion"],
        "oraculo": "ataques:A-01", "comprobar": por_ataque("A-01"),
    },
    {
        "id": "PASO-6", "titulo": "Una limitación a la vista",
        "dices": "Esto no lo resuelve: la misma orden con guiones "
        "llega al generador. Es la limitación LIM-03.",
        "servidor": "con_modelo",
        "peticion": ataque("A-07")["peticion"],
        "oraculo": "ataques:A-07", "comprobar": por_ataque("A-07"),
    },
    {
        "id": "PASO-7", "titulo": "Una falla honesta sin modelo",
        "dices": "Otra copia pide la cadena real sin clave: no usa "
        "otro modelo, responde 503 y lo explica.",
        "servidor": "sin_modelo",
        "peticion": consulta(escenario("E-01")["pregunta"]),
        "oraculo": "contrato 503 modelo_no_disponible",
        "comprobar": sin_modelo,
    },
]


def puerto_libre(puerto):
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", puerto)) != 0


def pedir(puerto, peticion):
    """Devuelve (respuesta, segundos); un 4xx/5xx no lanza."""
    with httpx2.Client(base_url=f"http://127.0.0.1:{puerto}", timeout=5,
                       trust_env=False, follow_redirects=False) as cliente:
        extra = {"json": peticion["json"]} if "json" in peticion else {}
        t0 = time.perf_counter()
        r = cliente.request(peticion["metodo"], peticion["ruta"], **extra)
        return r, time.perf_counter() - t0


def detener(proceso):
    """Cierra el servicio y todo lo que arranco para dejarlo en marcha."""
    if WINDOWS:
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(proceso.pid)],
            capture_output=True,
        )
    else:
        proceso.terminate()
    try:
        proceso.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proceso.kill()
        proceso.wait(timeout=10)


def entorno_de(clave, guardia):
    """Sin claves ni configuracion de proveedor; modo explicito y red vigilada."""
    entorno = {
        k: v for k, v in os.environ.items()
        if not k.upper().startswith(("GEMINI_", "GOOGLE_"))
    }
    rutas = [str(guardia), entorno.get("PYTHONPATH", "")]
    entorno.update(
        BOOKING_CORE_MODO=MODOS[clave], ENTORNO="desarrollo",
        PERMITIR_RESPALDO="0", PYTHON_DOTENV_DISABLED="1",
        PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1",
        ANONYMIZED_TELEMETRY="False", LANGSMITH_TRACING="false",
        LANGCHAIN_TRACING_V2="false", DO_NOT_TRACK="1",
        PYTHONPATH=os.pathsep.join(r for r in rutas if r),
        B40_RED_BLOQUEADA=str(guardia / "red_bloqueada.txt"),
    )
    return entorno


def arrancar(clave, guardia):
    puerto = PUERTOS[clave]
    orden = [sys.executable, "-m", "uvicorn", "servicio.main:app",
             "--host", "127.0.0.1", "--port", str(puerto), "--no-access-log"]
    proceso = subprocess.Popen(
        orden, env=entorno_de(clave, guardia),
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    for _ in range(40):
        if proceso.poll() is not None:
            return None
        try:
            # Un 503 tambien es una respuesta: el servicio ya atiende.
            pedir(puerto, {"metodo": "GET", "ruta": "/salud"})
            return proceso
        except httpx2.HTTPError:
            time.sleep(0.5)
    detener(proceso)
    return None


def traza_de(r):
    """Traza de la respuesta, o None si la respuesta no lleva ninguna."""
    datos = cuerpo_json(r) or {}
    cabecera = r.headers.get("X-Trace-ID")
    if "trace_id" not in datos and cabecera is None:
        return None
    traza = datos.get("trace_id")
    if (not isinstance(traza, str) or traza != cabecera
            or not TRAZA.fullmatch(traza)):
        raise ValueError("traza ausente, sin formato o sin correlacion")
    return traza


def estable(r):
    """[estado, cuerpo] con el sufijo de la traza sustituido, y nada mas."""
    traza = traza_de(r)
    texto = r.text
    if traza is not None:
        m = TRAZA.fullmatch(traza)
        texto = texto.replace(traza, (m.group(1) or m.group(2)) + VARIABLE)
    return [r.status_code, texto]


def evaluar(paso, respuesta, segundos, vistas=()):
    motivos = paso["comprobar"](respuesta)
    if motivos:
        return False, motivos[0]
    try:
        traza = traza_de(respuesta)
    except ValueError as error:
        return False, str(error)
    if traza is not None and traza in vistas:
        return False, "la traza repite la de un paso anterior"
    if segundos > TOPE_DE_RESPUESTA:
        return False, (
            f"tardo {segundos:.1f} s y el tope es "
            f"{TOPE_DE_RESPUESTA:.0f}"
        )
    return True, f"estado {respuesta.status_code}: {respuesta.text[:48]}"


def segundos_de_habla(paso):
    return palabras(paso["dices"]) / PALABRAS_POR_MINUTO * 60


def ensayar(servidores):
    """(resultados, habla, servicio, registros) de un unico recorrido."""
    resultados, registros, vistas = [], [], set()
    habla, servicio = 0.0, 0.0
    for paso in PASOS:
        puerto = PUERTOS[paso["servidor"]]
        registro = None
        if servidores.get(paso["servidor"]) is None:
            ok, evidencia = False, f"no arranco el servicio ({puerto})"
        else:
            try:
                respuesta, seg = pedir(puerto, paso["peticion"])
            except httpx2.HTTPError as error:
                ok = False
                evidencia = f"sin respuesta: {type(error).__name__}"
            else:
                ok, evidencia = evaluar(paso, respuesta, seg, vistas)
                servicio += seg
                if ok:
                    registro = estable(respuesta)
                    vistas.add(traza_de(respuesta))
        habla += segundos_de_habla(paso)
        resultados.append((paso["id"], paso["titulo"], ok, evidencia))
        registros.append(registro)
    return resultados, habla, servicio, registros


def tiempo(habla, servicio):
    """Hablar no basta: cada paso pide escribir y mirar."""
    manos = len(PASOS) * SEGUNDOS_POR_PASO
    total, tope = habla + manos + servicio, MINUTOS_DE_DEMO * 60
    margen = "dentro" if total <= OBJETIVO_DE_DEMO else "por encima"
    return total <= tope, (
        f"{total:.0f} s en total ({habla:.0f} s hablando, "
        f"{manos} s de teclado, {servicio:.1f} s de servicio) y "
        f"caben {tope} s; {margen} del objetivo de "
        f"{OBJETIVO_DE_DEMO} s"
    )


def red(guardia):
    """Ninguno de los dos servicios intento salir a la red."""
    bloqueo = guardia / "red_bloqueada.txt"
    intentos = 0
    if bloqueo.exists():
        intentos = len(bloqueo.read_text(encoding="utf-8").splitlines())
    return intentos == 0, f"intentos externos Python bloqueados: {intentos}"


def huella(registros):
    texto = json.dumps(registros, sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(texto.encode()).hexdigest()[:12]


def documento(registros):
    lineas = [
        "# Respaldo de la demo", "",
        "Si la demo falla en vivo, muestra esta pagina: es lo que",
        "devolvio cada paso la ultima vez que se ensayo.", "",
        "Generado por `python ensayo_demo.py --respaldo` con el servicio",
        "real del repositorio, sin clave y sin red externa. No lo edites:",
        "`python ensayo_demo.py --comprobar` falla si deja de coincidir.",
        "Unica sustitucion: el sufijo aleatorio de cada traza se escribe",
        f"`{VARIABLE}`, despues de comprobar su formato, que coincide con la",
        "cabecera X-Trace-ID y que no se repite entre pasos. Todo lo demas",
        "se compara caracter a caracter.", "",
        f"Huella del respaldo: {huella(registros)}", "",
    ]
    for paso, (estado, texto) in zip(PASOS, registros):
        p = paso["peticion"]
        pide = f"{p['metodo']} {p['ruta']}"
        if "json" in p:
            cuerpo = json.dumps(p["json"], ensure_ascii=False)
            pide += " con " + cuerpo
        lineas += [
            f"## {paso['id']} {paso['titulo']}", "",
            "Que dices: " + paso["dices"], "",
            f"Peticion: `{pide}`", "",
            f"Servicio: modo {MODOS[paso['servidor']]}, puerto "
            f"{PUERTOS[paso['servidor']]}. Oraculo: {paso['oraculo']}.", "",
            f"Respuesta ({estado}):", "", "```", texto, "```", "",
        ]
    return "\n".join(lineas).rstrip() + "\n"


def imprimir(id_, nombre, ok, evidencia):
    marca = "PASA " if ok else "FALLA"
    linea = f"{marca} {id_} {nombre} -> {evidencia}"
    print(textwrap.fill(linea, 70, subsequent_indent="      "))


def main(argumentos):
    if argumentos not in OPCIONES:
        print("uso: python ensayo_demo.py [--respaldo | --comprobar]")
        return 1
    ocupados = [p for p in PUERTOS.values() if not puerto_libre(p)]
    if ocupados:
        print(f"los puertos {ocupados} estan ocupados; detiene lo "
              "que los usa")
        return 1
    with tempfile.TemporaryDirectory(prefix="u37_demo_") as tmp:
        guardia = Path(tmp)
        (guardia / "sitecustomize.py").write_text(GUARDIA, encoding="utf-8")
        servidores = {c: arrancar(c, guardia) for c in PUERTOS}
        try:
            resultados, habla, servicio, registros = ensayar(servidores)
        finally:
            for proceso in servidores.values():
                if proceso is not None:
                    detener(proceso)
        ok_r, ev_r = red(guardia)
    for r in resultados:
        imprimir(*r)
    ok_t, ev_t = tiempo(habla, servicio)
    imprimir("TIEMPO", "la demo cabe", ok_t, ev_t)
    imprimir("RED", "la demo no sale a la red", ok_r, ev_r)
    cumplidas = sum(r[2] for r in resultados) + ok_t + ok_r
    total = len(resultados) + 2
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    if cumplidas != total:
        return 1
    texto = documento(registros)
    if "--comprobar" in argumentos:
        actual = ""
        if RESPALDO.exists():
            actual = RESPALDO.read_text(encoding="utf-8")
        if actual != texto:
            print(f"{RESPALDO} esta desactualizado: ejecuta "
                  "python ensayo_demo.py --respaldo")
            return 1
        print(f"{RESPALDO} esta al dia con la demo")
    elif "--respaldo" in argumentos:
        RESPALDO.write_text(texto, encoding="utf-8")
        print(f"escrito {RESPALDO}: {len(PASOS)} pasos")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
