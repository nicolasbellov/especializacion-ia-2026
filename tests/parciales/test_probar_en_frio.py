"""Regresión FRIO-2: la prueba en frío identifica con precisión las secciones del README.

Defecto reproducido el 15/12/2026 en a760967: el encabezado de portada
«Manual de instalación y operación» contiene la clave "instalacion" y precede a
«Instalación para desarrollo». La búsqueda por subcadena devolvía el cuerpo de
la portada, sin bloques de código, y FRIO-2 fallaba con un README correcto.
Las exigencias no cambian: INSTALACION y ARRANQUE siguen siendo literales.
"""
from pathlib import Path

import probar_en_frio as p

CERCA = "~~~"
INSTALAR = CERCA + "bash\n" + "\n".join(p.INSTALACION) + "\n" + CERCA + "\n"
ARRANCAR = CERCA + "bash\n" + p.ARRANQUE + "\n" + CERCA + "\n"
PORTADA = "# Proyecto\n\n## Manual de instalación y operación\n\nResumen sin comandos.\n\n"
RESTO = "\n## Cómo arrancar\n\n" + ARRANCAR + "\n## Pruebas\nx\n"
README = PORTADA + "## Requisitos\nx\n\n## Instalación para desarrollo\n\nPasos:\n\n" + INSTALAR + RESTO


def instalacion(texto):
    return p.lineas_de_codigo(texto, "instalacion", "venv")


def test_portada_que_menciona_instalacion_no_oculta_la_seccion():
    assert tuple(instalacion(README)) == p.INSTALACION


def test_readme_del_repositorio_conserva_los_comandos_en_frio():
    texto = (Path(p.__file__).resolve().parent / "README.md").read_text(encoding="utf-8")
    assert tuple(instalacion(texto)) == p.INSTALACION
    assert p.lineas_de_codigo(texto, "arrancar", "uvicorn") == [p.ARRANQUE]


def test_comandos_fuera_de_la_seccion_canonica_no_cuentan():
    texto = "# Proyecto\n\n## Manual de instalación y operación\n\n" + INSTALAR + RESTO
    assert instalacion(texto) == []


def test_secciones_candidatas_duplicadas_no_se_adivinan():
    texto = README + "\n## Instalación con Docker\n\n" + INSTALAR
    assert instalacion(texto) == []


def test_titulo_dentro_de_un_bloque_no_es_seccion():
    texto = "# Proyecto\n\n~~~md\n## Instalación para desarrollo\n~~~\n\n" + INSTALAR + RESTO
    assert instalacion(texto) == []


def test_palabra_derivada_no_es_el_titulo_canonico():
    texto = README.replace("## Instalación para desarrollo", "## Instalaciones previas")
    assert instalacion(texto) == []


def test_exigencia_de_comandos_literales_intacta():
    sin_entorno = README.replace(INSTALAR, CERCA + "bash\npython -m pip install -r requirements-dev.txt\n" + CERCA + "\n")
    assert instalacion(sin_entorno) == []
    otro_manifiesto = README.replace("requirements-dev.txt", "requirements.txt")
    assert tuple(instalacion(otro_manifiesto)) != p.INSTALACION


def test_arranque_exige_titulo_canonico():
    texto = README.replace("## Requisitos\nx\n", "## Antes de arrancar\nx\n")
    assert p.lineas_de_codigo(texto, "arrancar", "uvicorn") == [p.ARRANQUE]
    sin_seccion = texto.replace("## Cómo arrancar", "## Puesta en marcha")
    assert p.lineas_de_codigo(sin_seccion, "arrancar", "uvicorn") == []
