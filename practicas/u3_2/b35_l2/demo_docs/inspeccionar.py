import argparse
import importlib
import json

from fastapi.testclient import TestClient


def main():
    parser = argparse.ArgumentParser(description="Inspeccionar OpenAPI de una version")
    parser.add_argument("modulo", choices=("main_v1", "main_v2", "main_v3"))
    args = parser.parse_args()
    modulo = importlib.import_module(args.modulo)
    with TestClient(modulo.app) as cliente:
        r = cliente.get("/openapi.json")
        r.raise_for_status()
        esquema = r.json()
    operacion = esquema["paths"]["/consultas"]["post"]
    contenido = operacion["requestBody"]["content"]["application/json"]
    print("resumen:", operacion.get("summary"))
    print("descripcion:", repr(operacion.get("description")))
    print("cuerpo de la peticion:", json.dumps(contenido["schema"]))
    respuesta_200 = operacion["responses"]["200"]["content"]
    print("respuesta 200:", json.dumps(respuesta_200["application/json"]["schema"]))
    print("esquemas definidos:", sorted(esquema.get("components", {}).get("schemas", {})))


if __name__ == "__main__":
    main()
