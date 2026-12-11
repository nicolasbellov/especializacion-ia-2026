"""Diagnóstico individual offline de un escenario sintético de la matriz propia."""
import argparse
import json
import os
from unittest.mock import patch
from ejecutar_matriz import abrir_cliente, cargar, motivos_de_falla

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("id")
    a = p.parse_args()
    e = next((e for e in cargar() if e["id"] == a.id), None)
    if e is None:
        p.error("ID de matriz desconocido")
    pet = e["peticion"]
    with patch.dict(os.environ, {"BOOKING_CORE_MODO": "offline", "PYTHON_DOTENV_DISABLED": "1"}):
        with abrir_cliente() as c:
            r = c.request(pet["metodo"], pet["ruta"], json=pet.get("json"))
    print(f"{e['id']}: HTTP {r.status_code}")
    print(json.dumps(r.json(), ensure_ascii=False, indent=2))
    motivos = motivos_de_falla(e["esperado"], r)
    print("Motivos:", motivos)
    return 1 if motivos else 0

if __name__ == "__main__":
    raise SystemExit(main())
