import json

from fastapi.testclient import TestClient
from main_v3 import app


if __name__ == "__main__":
    with TestClient(app) as cliente:
        r = cliente.get("/openapi.json")
        r.raise_for_status()
        esquemas = r.json()["components"]["schemas"]
    print(json.dumps(esquemas["Consulta"], indent=2, ensure_ascii=False))
