"""B38/L3: siete controles ENT. No acredita autenticidad de una revision."""
import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote

RAIZ = Path(__file__).resolve().parent
SECCIONES = ("Requisitos", "Configuración", "Cómo arrancar",
             "Cómo comprobar que funciona", "Cómo detener", "Problemas frecuentes")
CRITERIOS = [f"VC-{n}" for n in range(1, 7)]
DECISIONES = {"aceptado", "rechazado", "aplazado"}
RUTA_REVISION = Path("docs/verificacion_cruzada.md")


def leer(ruta):
    p = RAIZ / ruta
    return p.read_text(encoding="utf-8") if p.is_file() else None


def procedimiento(texto):
    # La primera sección vigente precede al historial académico conservado.
    return texto.split("\n## Módulo 3 · U3.1", 1)[0]


def seccion(texto, titulo):
    m = re.search(r"^## " + re.escape(titulo) + r"\s*\n(.*?)(?=^## |\Z)",
                  procedimiento(texto), re.M | re.S)
    return m.group(1) if m else ""


def configuracion():
    env = os.environ.copy()
    for nombre in list(env):
        if nombre.upper() in {"GEMINI_API_KEY", "ENTORNO", "BOOKING_CORE_API_URL"} or nombre.upper().startswith("COMPOSE_"):
            env.pop(nombre, None)
    r = subprocess.run(
        ["docker", "compose", "--env-file", ".env.example", "-f", "compose.yaml",
         "-p", "booking-core-ai", "config", "--format", "json"],
        cwd=RAIZ, env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace")
    # No mostrar stdout/stderr: Compose resuelve variables.
    return json.loads(r.stdout) if r.returncode == 0 else None


def servicios(datos):
    return datos.get("services", {}) if isinstance(datos, dict) else {}


def imagen_fijada(imagen):
    if not isinstance(imagen, str) or not imagen:
        return False
    if re.search(r"@sha256:[a-fA-F0-9]{64}$", imagen):
        return True
    nombre = imagen.rsplit("/", 1)[-1]
    return ":" in nombre and nombre.rsplit(":", 1)[-1] not in ("", "latest")


def composicion_valida():
    ss = servicios(configuracion())
    if len(ss) < 2:
        return False, "Compose invalido o menos de dos servicios"
    if any(not imagen_fijada(s.get("image")) for s in ss.values()):
        return False, "hay imagenes sin etiqueta explicita o latest"
    if not any(s.get("depends_on") for s in ss.values()):
        return False, "ningun servicio declara depends_on"
    return True, f"servicios {sorted(ss)} con imagen fijada y depends_on"


def readme_con_secciones():
    texto = leer("README.md") or ""
    titulos = re.findall(r"^## (.+)$", procedimiento(texto), re.M)
    faltan = [s for s in SECCIONES if s not in titulos]
    return not faltan, f"faltan secciones: {faltan}" if faltan else "las 6 secciones estan"


def variables_documentadas():
    ejemplo = leer(".env.example") or ""
    doc = seccion(leer("README.md") or "", "Configuración")
    nombres = re.findall(r"^([A-Z][A-Z0-9_]*)=", ejemplo, re.M)
    faltan = [n for n in nombres if not re.search(r"\b" + re.escape(n) + r"\b", doc)]
    return bool(nombres) and not faltan, f"variables sin documentar: {faltan}" if faltan or not nombres else f"documentadas: {nombres}"


def archivos_existentes():
    texto = leer("README.md") or ""
    # Links locales de todo el README y nombres de archivos ejecutables
    # del procedimiento vigente. Excluir solo artefactos generados localmente.
    refs = set()
    for enlace in re.findall(r"\]\(([^)\s]+)\)", texto):
        if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:|^#", enlace):
            refs.add(unquote(enlace.split("#", 1)[0]))
    actual = procedimiento(texto)
    refs.update(re.findall(r"(?<![\w./-])(?:[\w.-]+/)*[\w.-]+\.(?:py|yaml|yml|txt|md)(?![\w.-])", actual))
    refs.update(re.findall(r"(?<![\w./-])(?:[\w.-]+/)*Dockerfile\b", actual))
    # El corpus mencionado es una fuente dentro del directorio versionado.
    faltan = []
    for ref in sorted(refs):
        ruta = RAIZ / ref
        if ruta.is_file():
            continue
        if "/" not in ref and (RAIZ / "data/corpus_b24_l3" / ref).is_file():
            continue
        faltan.append(ref)
    return bool(refs) and not faltan, f"archivos no encontrados: {faltan}" if faltan else f"{len(refs)} referencias de archivo existentes"


def puertos_documentados():
    ss = servicios(configuracion())
    publicados = {str(p["published"]) for s in ss.values()
                  for p in s.get("ports", []) if isinstance(p, dict) and p.get("published")}
    doc = seccion(leer("README.md") or "", "Cómo arrancar")
    faltan = [p for p in sorted(publicados) if not re.search(r"https?://[^\s/]+:" + re.escape(p) + r"\b", doc)]
    return bool(publicados) and not faltan, f"puertos sin documentar: {faltan}" if faltan or not publicados else f"puertos documentados: {sorted(publicados)}"


def revisar_registro(texto):
    errores = []
    if not texto or re.search(r"^Estado:.*PENDIENTE", texto, re.M | re.I):
        return False, "revision aun pendiente; no se acredita ENT-6"
    for campo in ("Revisor", "Repositorio revisado", "Fecha"):
        m = re.search(r"^" + re.escape(campo) + r": (.+)$", texto, re.M)
        if not m or m.group(1).strip().lower() in {"pendiente", "por completar"}:
            errores.append(f"falta {campo} valido")
        elif campo == "Fecha":
            try:
                datetime.date.fromisoformat(m.group(1).strip())
            except ValueError:
                errores.append("Fecha debe ser AAAA-MM-DD")
    if not re.search(r"^Se siguió únicamente: README\.md\s*$", texto, re.M):
        errores.append("falta declaracion README exclusivo")
    estados = {}
    for c in CRITERIOS:
        ms = re.findall(r"^- " + c + r" \([^)]+\): (PASA|FALLA) - (\S.*)$", texto, re.M)
        if len(ms) != 1:
            errores.append(f"{c} sin resultado unico PASA o FALLA")
        else:
            estados[c] = ms[0][0]
    hallazgos = re.findall(r"^- Hallazgo \d+ \((VC-[1-6])\): \S.*\n  Decisión: (\w+) - \S.*$", texto, re.M)
    declarados = re.findall(r"^- Hallazgo\b.*$", texto, re.M)
    if len(declarados) != len(hallazgos):
        errores.append("hallazgo sin formato o decision completa")
    for _, decision in hallazgos:
        if decision not in DECISIONES:
            errores.append("decision invalida")
    citados = {c for c, _ in hallazgos}
    for c, estado in estados.items():
        if estado == "FALLA" and c not in citados:
            errores.append(f"{c} falla sin hallazgo")
    if not hallazgos and not re.search(r"^(?:- )?Sin hallazgos\.?\s*$", texto, re.M):
        errores.append("sin hallazgos ni declaracion explicita")
    return not errores, "; ".join(errores) if errores else f"{len(estados)} criterios y {len(hallazgos)} hallazgos"


def revision_valida():
    return revisar_registro(leer(RUTA_REVISION))


def sin_secretos():
    ss = servicios(configuracion())
    if not ss:
        return False, "no se pudieron determinar imagenes"
    resultados = []
    for imagen in sorted({s.get("image", "") for s in ss.values()}):
        if not imagen_fijada(imagen):
            return False, "imagen no identificada"
        r = subprocess.run([sys.executable, "buscar_secretos.py", imagen],
                           cwd=RAIZ, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        resultados.append((imagen, r.returncode == 0))
    return all(ok for _, ok in resultados), "; ".join(f"{im}: {'SEC 5/5' if ok else 'SEC FALLA'}" for im, ok in resultados)


COMPROBACIONES = [
    ("ENT-1", "composicion con dos servicios", composicion_valida),
    ("ENT-2", "README con las secciones", readme_con_secciones),
    ("ENT-3", "variables explicadas", variables_documentadas),
    ("ENT-4", "archivos citados existen", archivos_existentes),
    ("ENT-5", "puertos documentados", puertos_documentados),
    ("ENT-6", "verificacion cruzada registrada", revision_valida),
    ("ENT-7", "sin secretos", sin_secretos),
]


def ejecutar():
    cumplidas = 0
    for id_, descripcion, prueba in COMPROBACIONES:
        try:
            ok, evidencia = prueba()
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
            ok, evidencia = False, f"error: {type(error).__name__}"
        print(f"{'PASA ' if ok else 'FALLA'} {id_} {descripcion} -> {evidencia}")
        cumplidas += int(ok)
    print(f"\n{cumplidas} de {len(COMPROBACIONES)} comprobaciones cumplidas")
    return cumplidas == len(COMPROBACIONES)


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)
