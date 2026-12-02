import importlib

from fastapi.testclient import TestClient


if __name__ == "__main__":
    for nombre in ("main_v1", "main_v2"):
        modulo = importlib.import_module(nombre)
        with TestClient(modulo.app, raise_server_exceptions=False) as cliente:
            r = cliente.post("/consultas", json={"texto": "hola"})
            print(nombre, r.status_code, r.text)
