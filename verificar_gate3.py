"""Calcula el puntaje del Gate 3 con la evidencia del proyecto.

Uso:
    python verificar_gate3.py                # sin Docker: provisional
    python verificar_gate3.py --con-docker   # tambien lo que vive en
                                             # los contenedores
    python verificar_gate3.py --escribir     # guarda docs/gate3.md
Se ejecuta desde la raiz del repositorio, con los cambios confirmados en
Git: la suite protegida y la prueba en frio solo ven lo confirmado. Con
--con-docker, el propio verificador maneja los contenedores del proyecto
booking-core-ai y ninguno mas: parte con todo apagado (la prueba en frio y
la demo necesitan el puerto 8000), la fuente "stack" levanta y apaga la
solucion, y se vuelve a levantar la composicion offline para "compose",
"secretos", "ejecucion" y "registro". Al terminar deja todo apagado.

El resultado es una autoevaluacion automatica del autor. No es la
aprobacion academica del Gate, que decide quien evalua, y nunca dice
APRUEBA sin la evidencia de los contenedores.

Adaptacion de U3.7 a Booking Core AI, sin tocar criterios, pesos ni umbral:
- "pytest" es la suite protegida (copia del commit, sin .env, red externa
  de Python bloqueada) y no un pytest suelto sobre el arbol de trabajo.
- "compose" y la imagen de "secretos" necesitan Docker en este proyecto.
- "transferencia" no tiene verificador porque la transferencia a un
  tercero (B45/L2) no se realizo: es evidencia humana pendiente, cuenta
  0 de 1 y se muestra aparte de lo que falla y de lo que se omite.
- Ninguna fuente recibe claves ni configuracion de proveedor, y todas
  corren con la red externa de Python vigilada.
"""

import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

from registrar_ejecucion import DC
from rubrica_gate3 import (
    CRITERIOS, ENTREGABLES, NO_COMPENSABLES, UMBRAL,
)
from verificar_suite_global import GUARDIA

INFORME = Path("docs/gate3.md")
TOPE_DE_UNA_FUENTE = 300
# Construir las imagenes desde cero no cabe en el tope comun.
TOPE_CON_CONSTRUCCION = 900
PY = sys.executable
IMAGEN = "booking-core-ai:0.4"
IA = [
    "tests/parciales/test_orquestador.py",
    "tests/parciales/test_fundamentacion.py",
    "tests/parciales/test_modelo.py",
    "tests/test_respaldo_b41.py",
    "tests/parciales/test_recuperador.py",
    "tests/parciales/test_prompt.py",
]
# fuente -> (orden, requiere Docker)
FUENTES = {
    "ficha": ([PY, "verificar_ficha_completa.py"], False),
    "decisiones": ([PY, "verificar_decisiones.py"], False),
    "frio": ([PY, "probar_en_frio.py"], False),
    "demo": ([PY, "ensayo_demo.py"], False),
    "respaldo": ([PY, "ensayo_demo.py", "--comprobar"], False),
    "mitigaciones": ([PY, "verificar_mitigaciones.py"], False),
    "ia": ([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", *IA], False),
    "servicio": ([PY, "verificar_servicio.py"], False),
    "api_md": ([PY, "generar_api_md.py", "--comprobar"], False),
    "dockerfile": ([PY, "verificar_dockerfile.py"], False),
    "pytest": ([PY, "verificar_suite_global.py"], False),
    "matriz": ([PY, "verificar_matriz.py"], False),
    "parciales": ([PY, "verificar_parciales.py"], False),
    "riesgos": ([PY, "verificar_riesgos.py"], False),
    "secretos": ([PY, "buscar_secretos.py", "--sin-imagen"], False),
    "readme": ([PY, "verificar_readme.py"], False),
    "guion": ([PY, "medir_guion.py"], False),
    "stack": ([PY, "verificar_stack.py"], True),
    "compose": ([PY, "verificar_entrega.py"], True),
    "ejecucion": ([PY, "verificar_ejecucion.py"], True),
    "registro": ([PY, "verificar_registro.py"], True),
}
# Con Docker, la fuente tambien mira dentro de la imagen construida.
CON_IMAGEN = {"secretos": [PY, "buscar_secretos.py", IMAGEN]}
# Fuentes cuya salida es la de pytest.
DE_PYTEST = {"ia", "pytest"}
TOPES = {"stack": TOPE_CON_CONSTRUCCION}
# fuente -> por que ningun programa la puede dar por cumplida todavia
EVIDENCIA_HUMANA = {
    "transferencia": "la transferencia a un tercero (B45/L2) no se "
                     "realizo: no hay lector independiente ni "
                     "observaciones que verificar",
}
# Pendientes declarados del proyecto. DEC-7 ya resta en la fuente
# "decisiones"; CA-07 y CA-09 no pertenecen a ninguna fuente de la rubrica.
PENDIENTES_DECLARADOS = [
    "DEC-7: decisiones y limitaciones contrastadas con las observaciones "
    "de un lector independiente (bloqueada hasta B45/L2).",
    "CA-07: diez consultas con Gemini real e indice cargado en menos de "
    "20 segundos (exige consumir el proveedor; no se ejecuto).",
    "CA-09: revision humana de cada respuesta frente al corpus original.",
]
LIMITES_DEL_INFORME = [
    "Que el Gate este aprobado: es una autoevaluacion automatica del "
    "autor; la aprobacion academica la decide quien evalua.",
    "Que la presentacion se haya construido: solo se mide el guion.",
    "Que el tiempo de la demo sea el de una persona real: es una "
    "estimacion con 130 palabras por minuto.",
    "Que los criterios no compensables sean los definitivos: son una "
    "propuesta del equipo de diseno instruccional que el validador "
    "debe confirmar.",
    "Lo que solo confirma el evaluador (ver la seccion anterior).",
    "Lo que viva en los contenedores, si el modo fue sin Docker.",
    "La cadena real con Gemini y Chroma: toda la evidencia es del modo "
    "offline, sin clave y sin llamar a ningun proveedor.",
    "La evidencia pendiente (ver la seccion de ese nombre).",
]
CUMPLIDAS = re.compile(
    r"(\d+) de (\d+) (?:comprobaciones|reglas|pasos)"
)
MARCAS_DE_FALLO = ("FALLA", "FAILED", "BLOQUEADA")
PROVEEDOR = ("GEMINI_", "GOOGLE_")


def cifras_de_pytest(salida):
    cuentas = {}
    for clave in ("passed", "failed", "error"):
        hallados = re.findall(rf"(\d+) {clave}", salida)
        cuentas[clave] = sum(int(n) for n in hallados)
    return cuentas["passed"], sum(cuentas.values())


def leer_cifras(salida, codigo, es_pytest=False):
    """(cumplidas, total) de lo que imprime un verificador."""
    if es_pytest:
        cumplidas, total = cifras_de_pytest(salida)
        if total:
            if codigo != 0 and cumplidas == total:
                total += 1  # algo fallo ademas de las pruebas
            return cumplidas, total
    vistas = CUMPLIDAS.findall(salida)
    if vistas:
        cumplidas, total = map(int, vistas[-1])
        if codigo != 0 and cumplidas == total:
            total += 1  # algo fallo despues de la cuenta
        return cumplidas, total
    return (1, 1) if codigo == 0 else (0, 1)


def primera_causa(salida, codigo):
    """La primera linea que explica un fallo, ya sin sangrias."""
    lineas = salida.splitlines()
    for i, linea in enumerate(lineas):
        if linea.startswith(MARCAS_DE_FALLO) and " " in linea:
            causa = [linea.split(" ", 1)[1].strip()]
            for siguiente in lineas[i + 1:]:
                if not siguiente.startswith("      "):
                    break
                causa.append(siguiente.strip())
            return " ".join(causa)
    utiles = [l.strip() for l in lineas if l.strip()]
    return utiles[-1] if codigo != 0 and utiles else ""


def entorno():
    """El de quien ejecuta, sin proveedor y con el modo offline explicito."""
    limpio = {
        k: v for k, v in os.environ.items()
        if not k.upper().startswith(PROVEEDOR)
    }
    limpio.update(
        BOOKING_CORE_MODO="offline", ENTORNO="desarrollo",
        PERMITIR_RESPALDO="0", PYTHON_DOTENV_DISABLED="1",
        PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1",
        ANONYMIZED_TELEMETRY="False", LANGSMITH_TRACING="false",
        LANGCHAIN_TRACING_V2="false", DO_NOT_TRACK="1",
    )
    return limpio


def orden_de(nombre, con_docker=False):
    if con_docker and nombre in CON_IMAGEN:
        return CON_IMAGEN[nombre]
    return FUENTES[nombre][0]


def usa_docker(nombre, con_docker=False):
    return FUENTES[nombre][1] or (con_docker and nombre in CON_IMAGEN)


def ajustar_por_red(cumplidas, total, causa, intentos):
    """Un intento de salir a la red cuenta como una comprobacion fallida."""
    if not intentos:
        return cumplidas, total, causa
    if cumplidas == total:
        total += 1
    return cumplidas, total, (
        f"intentos externos Python bloqueados: {intentos}"
    )


def correr_fuente(nombre, con_docker=False):
    """(cumplidas, total, causa del primer fallo o cadena vacia)."""
    orden = orden_de(nombre, con_docker)
    tope = TOPES.get(nombre, TOPE_DE_UNA_FUENTE)
    with tempfile.TemporaryDirectory(prefix="gate3_") as tmp:
        guardia = Path(tmp)
        bloqueo = guardia / "red_bloqueada.txt"
        (guardia / "sitecustomize.py").write_text(GUARDIA, encoding="utf-8")
        env = entorno()
        rutas = [str(guardia), env.get("PYTHONPATH", "")]
        env.update(
            PYTHONPATH=os.pathsep.join(r for r in rutas if r),
            B40_RED_BLOQUEADA=str(bloqueo),
        )
        try:
            r = subprocess.run(
                orden, capture_output=True, text=True, encoding="utf-8",
                errors="replace", env=env, timeout=tope,
            )
        except subprocess.TimeoutExpired:
            return 0, 1, f"tardo mas de {tope} s"
        intentos = 0
        if bloqueo.exists():
            intentos = len(bloqueo.read_text(encoding="utf-8").splitlines())
    salida = r.stdout + r.stderr
    cumplidas, total = leer_cifras(
        salida, r.returncode, nombre in DE_PYTEST
    )
    causa = primera_causa(salida, r.returncode)
    return ajustar_por_red(
        cumplidas, total, causa if cumplidas != total else "", intentos
    )


def puntuar(resultados):
    """[(criterio, puntos, evidencia)] con la media por fuente."""
    filas = []
    for c in CRITERIOS:
        usadas = [f for f in c["fuentes"] if f in resultados]
        if not usadas:
            filas.append((c, 0.0, "sin evidencia"))
            continue
        fracciones = [
            resultados[f][0] / resultados[f][1] for f in usadas
        ]
        puntos = c["peso"] * sum(fracciones) / len(fracciones)
        evidencia = ", ".join(
            f"{f} {resultados[f][0]}/{resultados[f][1]}"
            + (" (humana, pendiente)" if f in EVIDENCIA_HUMANA else "")
            for f in usadas
        )
        filas.append((c, puntos, evidencia))
    return filas


def no_compensables_que_fallan(resultados):
    fallan = []
    for nc in NO_COMPENSABLES:
        if not nc["fuentes"]:
            continue  # solo lo confirma el evaluador
        usadas = [f for f in nc["fuentes"] if f in resultados]
        rotas = [
            f for f in usadas if resultados[f][0] != resultados[f][1]
        ]
        if not usadas:
            fallan.append((nc, "sin evidencia"))
        elif rotas:
            fallan.append((nc, "falla " + ", ".join(rotas)))
    return fallan


def decidir(puntaje, fallan, omitidas, respaldo_al_dia=True):
    """Primero lo que no se compensa, luego el umbral, luego lo que falta."""
    if fallan:
        return "NO APRUEBA", "un criterio no compensable falla"
    if puntaje < UMBRAL:
        return "NO APRUEBA", f"el puntaje no llega a {UMBRAL}"
    if omitidas:
        return "PROVISIONAL", (
            "faltan las comprobaciones con Docker: "
            + ", ".join(omitidas)
        )
    if not respaldo_al_dia:
        return "PROVISIONAL", (
            "el respaldo de la demo no esta al dia: ejecuta "
            "python ensayo_demo.py --respaldo"
        )
    return "APRUEBA", (
        f"puntaje de al menos {UMBRAL} y ningun no compensable falla; "
        "autoevaluacion automatica, no aprobacion academica"
    )


def nota(puntaje):
    """Nota de 1,0 a 7,0 con 60 % de exigencia: UMBRAL puntos dan 4,0."""
    if puntaje < UMBRAL:
        return 1.0 + 3.0 * puntaje / UMBRAL
    return 4.0 + 3.0 * (puntaje - UMBRAL) / (100 - UMBRAL)


def confirma_el_evaluador():
    """[(id, que confirma)] de lo que ningun programa puede comprobar."""
    return [
        (nc["id"], nc["evaluador"])
        for nc in NO_COMPENSABLES if "evaluador" in nc
    ]


def entregables_que_faltan():
    faltan = []
    for nombre, archivos in ENTREGABLES:
        ausentes = [a for a in archivos if not Path(a).is_file()]
        if ausentes:
            faltan.append((nombre, ausentes))
    return faltan


def huella(resultados):
    texto = json.dumps(resultados, sort_keys=True)
    return hashlib.sha256(texto.encode()).hexdigest()[:12]


def estado_de(nombre, resultados, omitidas):
    """Como quedo una fuente: no es lo mismo fallar que no haberse mirado."""
    if nombre in EVIDENCIA_HUMANA:
        return "HUMANA PENDIENTE"
    if nombre in omitidas:
        return "OMITIDA"
    if nombre not in resultados:
        return "SIN EJECUTAR"
    cumplidas, total = resultados[nombre]
    return "PASA" if cumplidas == total else "FALLA"


def version():
    """Commit que se evaluo y si habia cambios versionados sin confirmar."""
    def git(*args):
        r = subprocess.run(
            ["git", *args], capture_output=True, text=True,
            encoding="utf-8", errors="replace",
        )
        return r.returncode, r.stdout.strip()

    codigo, revision = git("rev-parse", "HEAD")
    if codigo != 0:
        return "sin repositorio Git"
    _, cambios = git("status", "--porcelain", "--untracked-files=no")
    limpio = "sin cambios versionados" if not cambios else (
        "CON cambios versionados sin confirmar"
    )
    return f"{revision} ({limpio})"


def informe(modo, resultados, filas, puntaje, fallan, veredicto,
            omitidas=(), causas=None, evaluado=""):
    causas = causas or {}
    rotos = {nc["id"]: motivo for nc, motivo in fallan}
    lineas = [
        "# Informe del Gate 3", "",
        "Autoevaluacion automatica del autor con la evidencia del",
        "repositorio. No es la aprobacion academica del Gate: esa la decide",
        "quien evalua, en la defensa.", "",
        f"Fecha: {datetime.date.today().isoformat()}",
        f"Modo: {modo}",
        f"Commit evaluado: {evaluado or 'no registrado'}",
        f"Huella de la evidencia: {huella(resultados)}",
        f"Puntaje: {puntaje:.1f} de 100 (umbral {UMBRAL})",
        f"Nota: {nota(puntaje):.1f} (escala 1 a 7; {UMBRAL} puntos "
        "dan 4.0)",
        f"Resultado automatico: {veredicto[0]} ({veredicto[1]})", "",
        "## Criterios", "",
        "| ID | Criterio | Peso | Puntos | Evidencia |",
        "|----|----------|------|--------|-----------|",
    ]
    for c, puntos, evidencia in filas:
        lineas.append(
            f"| {c['id']} | {c['nombre']} | {c['peso']} | "
            f"{puntos:.1f} | {evidencia} |"
        )
    lineas += [
        "", "## No compensables", "",
        "| ID | Criterio | Estado |",
        "|----|----------|--------|",
    ]
    for nc in NO_COMPENSABLES:
        sin_programa = "cumple" if nc["fuentes"] else "lo confirma el evaluador"
        estado = rotos.get(nc["id"], sin_programa)
        lineas.append(f"| {nc['id']} | {nc['nombre']} | {estado} |")
    lineas += [
        "", "## Lo que confirma el evaluador", "",
        "| ID | Que confirma |",
        "|----|--------------|",
    ]
    for id_, que in confirma_el_evaluador():
        lineas.append(f"| {id_} | {que} |")
    lineas += [
        "", "## Fuentes", "",
        "PASA y FALLA son fuentes que se ejecutaron. OMITIDA no se ejecuto",
        "porque necesita Docker. HUMANA PENDIENTE no la decide un programa",
        "y cuenta 0 de 1 hasta que exista la evidencia.", "",
        "| Fuente | Estado | Cumple | Primera causa |",
        "|--------|--------|--------|---------------|",
    ]
    for nombre in [*FUENTES, *EVIDENCIA_HUMANA]:
        estado = estado_de(nombre, resultados, omitidas)
        cifra = "-"
        if nombre in resultados:
            cifra = "{} de {}".format(*resultados[nombre])
        causa = causas.get(nombre, "").replace("|", "/") or "-"
        lineas.append(f"| {nombre} | {estado} | {cifra} | {causa} |")
    lineas += ["", "## Evidencia pendiente", ""]
    lineas += [
        f"- {nombre} (humana, cuenta 0 de 1): {motivo}."
        for nombre, motivo in EVIDENCIA_HUMANA.items()
    ]
    lineas += [f"- {pendiente}" for pendiente in PENDIENTES_DECLARADOS]
    lineas += [
        "", "## Entregables", "",
        "| Entregable | Archivos |",
        "|------------|----------|",
    ]
    for nombre, archivos in ENTREGABLES:
        lineas.append(f"| {nombre} | {', '.join(archivos)} |")
    lineas += ["", "## Lo que este informe no demuestra", ""]
    lineas += [f"- {limite}" for limite in LIMITES_DEL_INFORME]
    return "\n".join(lineas) + "\n"


def imprimir(marca, nombre, detalle):
    linea = f"{marca} {nombre} {detalle}"
    print(textwrap.fill(linea, 70, subsequent_indent="      "), flush=True)


def docker_responde():
    try:
        r = subprocess.run(
            ["docker", "info"], capture_output=True, timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return r.returncode == 0


def bajar():
    """Apaga solo el proyecto de este repositorio."""
    subprocess.run(
        DC + ["down"], capture_output=True, text=True,
        encoding="utf-8", errors="replace", env=entorno(),
    )


def levantar():
    """Vuelve a levantar la solucion offline; devuelve la causa si no pudo."""
    try:
        r = subprocess.run(
            DC + ["up", "-d", "--build", "--wait", "--wait-timeout", "120"],
            capture_output=True, text=True, encoding="utf-8",
            errors="replace", env=entorno(), timeout=TOPE_CON_CONSTRUCCION,
        )
    except subprocess.TimeoutExpired:
        return f"tardo mas de {TOPE_CON_CONSTRUCCION} s"
    if r.returncode == 0:
        return ""
    lineas = [x for x in (r.stdout + r.stderr).splitlines() if x.strip()]
    return lineas[-1][:150] if lineas else "sin mensaje"


def orden_de_ejecucion(con_docker):
    """Primero lo que necesita el puerto libre; lo de Docker, al final."""
    sin = [n for n in FUENTES if not usa_docker(n, con_docker)]
    con = [n for n in FUENTES if usa_docker(n, con_docker)]
    return sin, sorted(con, key=lambda n: n != "stack")


def correr_todas(con_docker):
    resultados, omitidas, causas = {}, [], {}
    if con_docker:
        bajar()
    try:
        _correr(con_docker, resultados, omitidas, causas)
    finally:
        if con_docker:
            bajar()
    return resultados, omitidas, causas


def _una(nombre, con_docker, resultados, causas):
    cumplidas, total, causa = correr_fuente(nombre, con_docker)
    resultados[nombre] = (cumplidas, total)
    marca = "PASA " if cumplidas == total else "FALLA"
    detalle = f"-> {cumplidas} de {total}"
    if causa:
        causas[nombre] = causa
        detalle += f": {causa}"
    imprimir(marca, nombre, detalle)


def _correr(con_docker, resultados, omitidas, causas):
    sin, con = orden_de_ejecucion(con_docker)
    for nombre in sin:
        _una(nombre, con_docker, resultados, causas)
    for nombre, motivo in EVIDENCIA_HUMANA.items():
        resultados[nombre] = (0, 1)
        causas[nombre] = motivo
        imprimir("PENDE", nombre, "-> 0 de 1, evidencia humana: " + motivo)
    for nombre in con:
        if not con_docker:
            omitidas.append(nombre)
            imprimir("OMITE", nombre, "-> requiere Docker")
            continue
        _una(nombre, con_docker, resultados, causas)
        if nombre == "stack":
            causa = levantar()
            if causa:
                imprimir("FALLA", "levantar", "-> " + causa)
    if not con_docker:
        for nombre in CON_IMAGEN:
            omitidas.append(nombre + " (imagen)")
            imprimir("OMITE", nombre + " (imagen)", "-> requiere Docker")


def main(argumentos):
    # La consola de Windows no escribe todos los caracteres.
    sys.stdout.reconfigure(errors="replace")
    if set(argumentos) - {"--con-docker", "--escribir"}:
        print("uso: python verificar_gate3.py [--con-docker] [--escribir]")
        return 1
    con_docker = "--con-docker" in argumentos
    faltan = entregables_que_faltan()
    if faltan:
        for nombre, ausentes in faltan:
            imprimir("FALTA", nombre, "-> " + ", ".join(ausentes))
        print(f"\n{len(faltan)} de {len(ENTREGABLES)} entregables "
              "incompletos: no hay nada que evaluar")
        return 1
    if con_docker and not docker_responde():
        imprimir("OMITE", "Docker", "-> no responde: se evalua sin Docker")
        con_docker = False
    evaluado = version()
    resultados, omitidas, causas = correr_todas(con_docker)
    filas = puntuar(resultados)
    puntaje = sum(p for _, p, _ in filas)
    print()
    for c, puntos, _ in filas:
        print(f"{c['id']} {c['nombre']:<40} "
              f"{puntos:>4.1f} / {c['peso']}")
    print(f"\nPuntaje: {puntaje:.1f} de 100 (umbral {UMBRAL})")
    print(f"Nota: {nota(puntaje):.1f} (escala 1 a 7; {UMBRAL} puntos "
          "dan 4.0)")
    print(f"Commit evaluado: {evaluado}")
    print(f"Huella de la evidencia: {huella(resultados)}")
    fallan = no_compensables_que_fallan(resultados)
    rotos = {nc["id"]: motivo for nc, motivo in fallan}
    for nc in NO_COMPENSABLES:
        if not nc["fuentes"]:
            continue
        motivo = rotos.get(nc["id"])
        detalle = nc["nombre"] + (f" -> {motivo}" if motivo else "")
        imprimir("FALLA" if motivo else "PASA ", nc["id"], detalle)
    for id_, que in confirma_el_evaluador():
        imprimir("EVALUA", id_, "-> " + que)
    for pendiente in PENDIENTES_DECLARADOS:
        imprimir("PENDE", "ficha", "-> " + pendiente)
    al_dia = resultados["respaldo"][0] == resultados["respaldo"][1]
    veredicto = decidir(puntaje, fallan, omitidas, al_dia)
    print()
    imprimir("Resultado automatico:", veredicto[0], f"({veredicto[1]})")
    if "--escribir" in argumentos:
        modo = "con Docker" if con_docker else "sin Docker"
        texto = informe(
            modo, resultados, filas, puntaje, fallan, veredicto,
            omitidas, causas, evaluado,
        )
        INFORME.write_text(texto, encoding="utf-8")
        print(f"escrito {INFORME}")
    return {"APRUEBA": 0, "PROVISIONAL": 2}.get(veredicto[0], 1)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
