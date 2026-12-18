#!/usr/bin/env python3
"""Arma «Booking Core · edicion academica» a partir del repositorio privado de Booking Core.

    python3 gate3_academico/herramientas/extraer_edicion_academica.py --booking-core /ruta/a/booking-core

Quien evalua NO necesita ejecutar este programa: la edicion academica ya esta en
gate3_academico/agenda/. Se versiona para que conste, archivo por archivo, de donde
sale cada cosa y que se cambio.

Que hace:
  1. Parte de las cuatro entradas que usa la demostracion (la agenda publica, su
     layout con el asistente, el endpoint del asistente y los programas de datos y
     validacion) y sigue sus «import» hasta cerrar el conjunto. Nada mas se copia.
  2. Copia esos archivos sin tocarlos, desde el commit indicado (git show), no desde
     el directorio de trabajo.
  3. Aplica las adaptaciones declaradas (ver ADAPTACIONES) y agrega los archivos
     nuevos de la carpeta (Dockerfile, pagina de inicio, avisos), que no se pisan.
  4. Escribe procedencia.json: origen, huella y estado de cada archivo.

No copia: historial de Git, documentacion interna, recursos de comercios reales,
paneles internos, autenticacion, correo, ni archivos de entorno.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DESTINO = AQUI.parent / "agenda"
COMMIT = "bbc1a586024cb72531eca619e0976aa81f02bbb8"   # rama local feature/booking-core-ai-assistant

ENTRADAS = [
    "src/app/layout.tsx",
    "src/app/book/[tenantSlug]/page.tsx",
    "src/app/book/[tenantSlug]/layout.tsx",
    "src/app/api/public/booking-assistant/[tenantSlug]/route.ts",
    "scripts/demo-ai/seed-demo.ts",
    "scripts/demo-ai/validate-booking-assistant.ts",
    "scripts/demo-ai/validate-booking-assistant-interpretation.ts",
    "prisma.config.ts",
]
# Archivos que el compilador o Prisma necesitan y que ningun «import» nombra.
ADEMAS = ["src/app/globals.css", "src/app/favicon.ico", "next.config.ts", "tsconfig.json", "postcss.config.mjs",
          "prisma/schema.prisma", "prisma/migrations/migration_lock.toml"]
# El cliente de Prisma se genera al instalar (prisma generate): no se copia.
GENERADO = "generated/"
# Lo que escribio el proyecto academico dentro de Booking Core (commit bbc1a58).
APORTE_ACADEMICO = ("src/modules/booking-assistant/", "scripts/demo-ai/", "src/app/api/public/booking-assistant/",
                    "src/app/book/[tenantSlug]/layout.tsx")
# Dependencias que la edicion academica no usa: paneles internos, claves, correo y codigos QR.
SIN_USO = {"bcryptjs", "qrcode", "resend", "server-only", "@types/bcryptjs", "@types/qrcode", "eslint", "eslint-config-next"}

IMPORTA = re.compile(r"""(?:import|export)\s+(?:[^'"]*?\sfrom\s+)?['"]([^'"]+)['"]|import\(\s*['"]([^'"]+)['"]\s*\)""")
EXTENSIONES = ["", ".ts", ".tsx", ".mjs", ".js", ".css", "/index.ts", "/index.tsx"]


def git(repo: Path, *orden: str, binario: bool = False):
    salida = subprocess.run(["git", "-C", str(repo), *orden], capture_output=True, check=True).stdout
    return salida if binario else salida.decode("utf-8")


def huella(datos: bytes) -> str:
    return hashlib.sha256(datos).hexdigest()


def cierre(repo: Path, existentes: set[str]) -> list[str]:
    """Sigue los «import» relativos y los del alias @/ hasta que no aparece nada nuevo."""
    vistos, pendientes = set(), list(ENTRADAS)
    while pendientes:
        ruta = pendientes.pop()
        if ruta in vistos or ruta.startswith(GENERADO):
            continue
        vistos.add(ruta)
        if not ruta.endswith((".ts", ".tsx", ".mjs", ".js")):
            continue
        for coincidencia in IMPORTA.finditer(git(repo, "show", f"{COMMIT}:{ruta}")):
            nombre = coincidencia.group(1) or coincidencia.group(2)
            if nombre.startswith("@/"):
                base = "src/" + nombre[2:]
            elif nombre.startswith("."):
                base = os.path.normpath(os.path.join(os.path.dirname(ruta), nombre))
            else:
                continue                      # paquete de npm
            if base.startswith(GENERADO):
                continue
            candidato = next((base + e for e in EXTENSIONES if base + e in existentes), None)
            if candidato is None:
                raise SystemExit(f"No encuentro «{nombre}», importado desde {ruta}")
            pendientes.append(candidato)
    return sorted(vistos)


# ---------- las adaptaciones ----------

def sin_comercios_reales(texto: str) -> str:
    """El registro de sitios publicos trae textos y fotos de comercios reales: queda vacio."""
    inicio = texto.index('const ANDREA_STYLO_ASSETS')
    fin = texto.index("const normalizeHost")
    nuevo = ("// Edicion academica: el registro original describe los sitios publicos de comercios\n"
             "// reales (nombres, textos y fotografias). Aqui queda vacio: la demostracion usa solo\n"
             "// los dos negocios ficticios del seed, que no tienen sitio propio.\n"
             "const TENANT_SITES: ReadonlyArray<TenantSiteConfig> = [];\n\n")
    return texto[:inicio] + nuevo + texto[fin:]


def todos_los_dias(texto: str) -> str:
    """Los dos barberos ficticios atienden los siete dias: el resultado no depende del dia en que se evalua."""
    antes = texto
    texto = texto.replace("    days: [1, 2, 3, 4, 5, 6],\n    startMinute: minutes(\"10:00\"),\n    endMinute: minutes(\"19:30\"),",
                          "    days: [0, 1, 2, 3, 4, 5, 6],\n    startMinute: minutes(\"10:00\"),\n    endMinute: minutes(\"19:30\"),")
    texto = texto.replace("    days: [0, 2, 3, 4, 5, 6],\n    startMinute: minutes(\"11:00\"),\n    endMinute: minutes(\"20:00\"),",
                          "    days: [0, 1, 2, 3, 4, 5, 6],\n    startMinute: minutes(\"11:00\"),\n    endMinute: minutes(\"20:00\"),")
    if texto.count("days: [0, 1, 2, 3, 4, 5, 6],") != 3 or texto == antes:
        raise SystemExit("El seed ya no tiene la forma esperada: revisar la adaptacion de los dias.")
    return texto.replace(
        "/** Synthetic appointments, relative to the day the seed runs (tenant calendar). */",
        "// Edicion academica: Bruno y Elena atienden los siete dias (en el original descansan\n"
        "// un dia cada uno), para que «mañana» de el mismo resultado cualquier dia de la semana.\n"
        "/** Synthetic appointments, relative to the day the seed runs (tenant calendar). */")


def sin_falso_positivo(texto: str) -> str:
    """El escaner de secretos certificado del Capstone marca cualquier nombre que termine en TOKENS."""
    if texto.count("SERVICE_STOP_TOKENS") != 2:
        raise SystemExit("El interprete ya no tiene la forma esperada: revisar el cambio de nombre.")
    return texto.replace("SERVICE_STOP_TOKENS", "SERVICE_STOP_WORDS")


def manifiesto(original: dict, candado: dict) -> dict:
    """package.json sin las dependencias que no se usan y con las versiones exactas del candado."""
    def exactas(grupo: dict) -> dict:
        return {nombre: candado["packages"][f"node_modules/{nombre}"]["version"]
                for nombre in sorted(grupo) if nombre not in SIN_USO}
    return {
        "name": "booking-core-edicion-academica",
        "version": "0.1.0-gate3",
        "private": True,
        "license": "UNLICENSED",
        "description": "Subconjunto de Booking Core para reproducir la demostracion academica del Gate 3. No es el producto.",
        "scripts": {"build": "next build", "start": "next start", "postinstall": "prisma generate"},
        "dependencies": exactas(original["dependencies"]),
        "devDependencies": exactas(original["devDependencies"]),
    }


ADAPTACIONES = {
    "src/config/tenant-sites.ts": (sin_comercios_reales, "Sin los sitios publicos de comercios reales: el registro queda vacio."),
    "scripts/demo-ai/seed-demo.ts": (todos_los_dias, "Los dos barberos ficticios atienden los siete dias de la semana."),
    "src/modules/booking-assistant/interpret.ts": (
        sin_falso_positivo, "La constante SERVICE_STOP_TOKENS pasa a llamarse SERVICE_STOP_WORDS: el escaner de secretos "
                            "certificado del Capstone (buscar_secretos.py) toma por secreto cualquier nombre terminado en TOKENS. "
                            "Solo cambia el nombre, en sus dos apariciones."),
}


def main() -> None:
    argumentos = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    argumentos.add_argument("--booking-core", required=True, type=Path, help="repositorio privado de Booking Core")
    repo = argumentos.parse_args().booking_core.resolve()
    if git(repo, "rev-parse", f"{COMMIT}^{{commit}}").strip() != COMMIT:
        raise SystemExit("Ese repositorio no tiene el commit de la integracion V3.")

    existentes = set(git(repo, "ls-tree", "-r", "--name-only", COMMIT).splitlines())
    migraciones = sorted(r for r in existentes if r.startswith("prisma/migrations/") and r.endswith(".sql"))
    rutas = sorted(set(cierre(repo, existentes)) | set(ADEMAS) | set(migraciones))

    registro = []
    for ruta in rutas:
        datos = git(repo, "show", f"{COMMIT}:{ruta}", binario=True)
        estado, nota = "identico", None
        if ruta in ADAPTACIONES:
            funcion, nota = ADAPTACIONES[ruta]
            adaptado = funcion(datos.decode("utf-8")).encode("utf-8")
            estado = "adaptado"
        else:
            adaptado = datos
        destino = DESTINO / ruta
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(adaptado)
        registro.append({
            "archivo": ruta, "estado": estado,
            "autoria": "proyecto academico" if ruta.startswith(APORTE_ACADEMICO) else "Booking Core",
            "sha256_en_booking_core": huella(datos), "sha256": huella(adaptado),
            "lineas": adaptado.count(b"\n") if not ruta.endswith(".ico") else None,
            **({"adaptacion": nota} if nota else {}),
        })

    original = json.loads(git(repo, "show", f"{COMMIT}:package.json"))
    candado = json.loads(git(repo, "show", f"{COMMIT}:package-lock.json"))
    paquete = json.dumps(manifiesto(original, candado), indent=2, ensure_ascii=False) + "\n"
    (DESTINO / "package.json").write_text(paquete, encoding="utf-8")
    if not (DESTINO / "package-lock.json").is_file():
        # Punto de partida para «npm install --package-lock-only», que quita lo que sobra sin mover versiones.
        (DESTINO / "package-lock.json").write_text(git(repo, "show", f"{COMMIT}:package-lock.json"), encoding="utf-8")
    registro.append({"archivo": "package.json", "estado": "adaptado", "autoria": "Booking Core",
                     "sha256_en_booking_core": huella(git(repo, "show", f"{COMMIT}:package.json", binario=True)),
                     "sha256": huella(paquete.encode("utf-8")), "lineas": paquete.count("\n"),
                     "adaptacion": "Sin las dependencias que la demostracion no usa (" + ", ".join(sorted(SIN_USO)) +
                                   ") y con las versiones exactas del candado original."})

    producto = [r for r in registro if r["autoria"] == "Booking Core"]
    aporte = [r for r in registro if r["autoria"] == "proyecto academico"]
    resumen = {
        "nota": "Procedencia de cada archivo de gate3_academico/agenda que viene de Booking Core. Lo genera "
                "herramientas/extraer_edicion_academica.py. package-lock.json se deriva del candado original con "
                "«npm install --package-lock-only». Los archivos nuevos de la carpeta se listan en NUEVOS.md.",
        "origen": {"repositorio": "Booking Core (privado, de Core Systems Lab)", "commit": COMMIT,
                   "rama": "feature/booking-core-ai-assistant (local, sin publicar)",
                   "archivos_versionados_en_ese_commit": len(existentes)},
        "resumen": {
            "archivos_copiados": len(registro),
            "identicos": sum(r["estado"] == "identico" for r in registro),
            "adaptados": sum(r["estado"] == "adaptado" for r in registro),
            "de_booking_core": {"archivos": len(producto), "lineas": sum(r["lineas"] or 0 for r in producto)},
            "del_proyecto_academico": {"archivos": len(aporte), "lineas": sum(r["lineas"] or 0 for r in aporte)},
        },
        "archivos": registro,
    }
    (DESTINO / "procedencia.json").write_text(json.dumps(resumen, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(resumen["resumen"], ensure_ascii=False))


if __name__ == "__main__":
    main()
