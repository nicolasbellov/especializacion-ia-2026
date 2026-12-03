"""Core: prueba negativa de pytest y rechazo de tabla incompleta sin escribir registro."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch
from xml.etree import ElementTree

from casos import CASOS
import registrar_pruebas as registro

RAIZ = Path(__file__).resolve().parent


def comprobar():
    incompleta = [c for c in CASOS if c["id"].startswith("V-") or
                  c["id"] in {"I-01", "I-02", "I-03"}]
    errores = registro.verificar_cobertura(incompleta)
    esperados = {"hay 3 casos invalidos y se piden 5",
                 "ningun caso invalido espera el estado 404",
                 "ningun caso invalido espera el estado 405"}
    if set(errores) != esperados or registro.verificar_cobertura(CASOS):
        raise RuntimeError("Cobertura inesperada")
    with patch.object(registro, "registrar") as escritura:
        codigo = registro.main("http://127.0.0.1:1", incompleta)
        if codigo != 1 or escritura.called:
            raise RuntimeError("Cobertura no bloqueo registro")
    print("COBERTURA INCOMPLETA: PASS (sin peticiones ni escritura)")

    env = os.environ.copy()
    env.update(BOOKING_CORE_MODO="offline", PYTHON_DOTENV_DISABLED="1",
               B36_MUTACION_INTERNA="1")
    for nombre in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GOOGLE_APPLICATION_CREDENTIALS"):
        env.pop(nombre, None)
    with tempfile.TemporaryDirectory() as tmp:
        xml = Path(tmp) / "pytest.xml"
        r = subprocess.run([sys.executable, "-X", "utf8", "-m", "pytest", "-q",
                            "tests/test_api.py", "--tb=short", "--junitxml", str(xml)],
                           cwd=RAIZ, env=env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=120)
        if r.returncode != 1 or not xml.exists():
            raise RuntimeError("Pytest no rechazo mutacion")
        nodos = ElementTree.parse(xml).findall(".//testcase")
        fallos = {n.attrib["name"] for n in nodos if n.find("failure") is not None}
        pases = {n.attrib["name"] for n in nodos if all(n.find(k) is None for k in
                                                       ("failure", "error", "skipped"))}
        todos = {f"test_caso[{c['id']}]" for c in CASOS}
        if (len(nodos) != len(CASOS) or fallos != {"test_caso[I-02]", "test_caso[I-03]"}
                or pases != todos - fallos):
            raise RuntimeError("Fallos pytest inesperados")
        print("PYTEST MUTACION: PASS (I-02/I-03 fallan; 13 pasan; exit 1)")


if __name__ == "__main__":
    try:
        comprobar()
    except Exception as exc:
        print("CORE NEGATIVO: FAIL", type(exc).__name__)
        raise SystemExit(1)
