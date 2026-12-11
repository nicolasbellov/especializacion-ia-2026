"""Prepara un caso modelo B44/L2 aislado; nunca modifica Booking Core AI.

La replica B42 no es el ZIP oficial. Se conserva su codigo exacto.
Los archivos auxiliares se construyen solo en el laboratorio hermano.
No instala paquetes, abre red, inicia servicios ni escribe el diario.
"""
from pathlib import Path
import subprocess
import sys

RAIZ = Path(__file__).resolve().parents[2]
CASO = RAIZ.parent / "asistente-ajeno-b44"
MINIMO = """# Asistente de soporte

Servicio de soporte hecho con FastAPI.

## Uso

    docker compose up

Abrir http://localhost:8000/docs
"""


def escribir(nombre, contenido):
    (CASO / nombre).write_text(contenido, encoding="utf-8", newline="\n")


def git(*args):
    subprocess.run(["git", "-C", str(CASO), *args], check=True)


def main():
    if CASO.exists():
        raise SystemExit("El caso ya existe: no se sobrescribe ni se elimina.")
    fuente = (RAIZ / "practicas/u3_5/modelo_soporte.py").read_bytes()
    runtime = (RAIZ / "requirements-runtime.txt").read_text(encoding="utf-8")
    desarrollo = (RAIZ / "requirements-dev.txt").read_text(encoding="utf-8")
    def seleccion(texto, nombres):
        filas = [l for l in texto.splitlines() if l.split("==")[0] in nombres]
        if len(filas) != len(nombres):
            raise ValueError("No se encontraron todas las dependencias fijadas")
        return "\n".join(filas) + "\n"
    req = seleccion(runtime, {"fastapi", "uvicorn", "pydantic"})
    dev = seleccion(desarrollo, {"pytest", "httpx2"})
    CASO.mkdir()
    (CASO / "modelo_soporte.py").write_bytes(fuente)
    escribir("requirements.txt", req)
    escribir("requirements-dev.txt", "-r requirements.txt\n" + dev)
    escribir(".gitignore", ".venv/\n__pycache__/\n.pytest_cache/\n")
    escribir("Dockerfile", 'FROM python:3.11-slim\nWORKDIR /app\nCOPY requirements.txt .\nRUN pip install --no-cache-dir -r requirements.txt\nCOPY modelo_soporte.py .\nCMD ["uvicorn", "modelo_soporte:crear_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]\n')
    escribir("compose.yaml", 'services:\n  api:\n    build: .\n    ports:\n      - "127.0.0.1:8000:8000"\n')
    escribir("test_soporte.py", '''from fastapi.testclient import TestClient
from modelo_soporte import crear_app

def test_salud():
    with TestClient(crear_app()) as c:
        r = c.get("/salud")
        assert r.status_code == 200 and r.json()["estado"] == "ok"

def test_consulta_y_envio():
    with TestClient(crear_app()) as c:
        r = c.post("/consultas", json={"pregunta": "plazo para devolver"})
        assert r.status_code == 200 and r.json()["fuentes"] == ["manual.pdf"]
        assert c.get("/envios/PED-1001").status_code == 200
''')
    escribir("README.md", MINIMO)
    git("init")
    git("add", "--", "README.md", "modelo_soporte.py", "requirements.txt",
        "requirements-dev.txt", ".gitignore", "Dockerfile", "compose.yaml", "test_soporte.py")
    git("-c", "user.name=Laboratorio academico", "-c",
        "user.email=laboratorio@example.invalid", "commit", "-m", "README minimo")
    git("status", "--short")
    print("Caso preparado:", CASO)
    print("Replica B42 intacta; Dockerfile, Compose y dos pruebas son adaptaciones de laboratorio.")
    print("Sin .env.example: la replica no utiliza configuracion de entorno.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
