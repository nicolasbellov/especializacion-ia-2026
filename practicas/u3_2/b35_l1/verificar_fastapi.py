"""Verifica las versiones exactas del laboratorio sin tocar Gate 2."""
from importlib.metadata import PackageNotFoundError, version

ESPERADAS = {
    "fastapi": "0.143.0",
    "uvicorn": "0.46.0",
    "pydantic": "2.13.3",
    "httpx2": "2.13.0",
}
for paquete, esperada in ESPERADAS.items():
    try:
        instalada = version(paquete)
    except PackageNotFoundError:
        raise SystemExit(f"Falta {paquete}. Ejecuta: pip install -r requirements.txt")
    print(paquete, instalada)
    if instalada != esperada:
        raise SystemExit(f"Version incorrecta de {paquete}: se espera {esperada}")

from fastapi import FastAPI
from pydantic import BaseModel

print("Importaciones correctas")
