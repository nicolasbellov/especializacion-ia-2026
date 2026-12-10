"""B36/L2: cliente HTTP externo. Ejecutar solo contra servicio academico offline."""
import argparse
from urllib.parse import urlsplit

import httpx2

from casos import CASOS, ejecutar_caso, salud_valida


def base_local(valor):
    try:
        u = urlsplit(valor)
        valido = (u.scheme == "http" and u.hostname in {"127.0.0.1", "localhost", "::1"}
                  and not u.username and not u.password and u.path in {"", "/"}
                  and not u.query and not u.fragment and u.port is not None
                  and 1 <= u.port <= 65535)
    except ValueError:
        valido = False
    if not valido:
        raise argparse.ArgumentTypeError("Usa una URL HTTP loopback con puerto, sin ruta ni credenciales.")
    return valor.rstrip("/")


def comprobar_api(cliente):
    salud = cliente.get("/salud")
    if salud.status_code != 200 or not salud_valida(salud.json()):
        print("Health check incorrecto; revisa el servicio academico.")
        return False
    spec = cliente.get("/openapi.json")
    if spec.status_code != 200:
        print("No se pudo comprobar OpenAPI.")
        return False
    d = spec.json()
    if (d.get("info", {}).get("title") != "Booking Core AI"
            or d.get("info", {}).get("version") != "0.4.0"):
        print("API inesperada; se requiere Booking Core AI 0.4.0.")
        return False
    return True


def main(base_url):
    # Desactivar proxies de entorno y redirects; no imprimir cuerpos ni errores crudos.
    with httpx2.Client(base_url=base_url, timeout=30, trust_env=False,
                       follow_redirects=False) as cliente:
        if not comprobar_api(cliente):
            return False
        cumplidos = 0
        for caso in CASOS:
            ok, estado, _ = ejecutar_caso(cliente, caso)
            print(f"{'PASA ' if ok else 'FALLA'} {caso['id']} {caso['metodo']} "
                  f"{caso['ruta']} -> esperado {caso['estado']}, obtenido {estado}")
            cumplidos += int(ok)
        print(f"\n{cumplidos} de {len(CASOS)} casos cumplidos")
        return cumplidos == len(CASOS)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Matriz B36 para servicio academico en modo offline")
    parser.add_argument("base", nargs="?", default="http://127.0.0.1:8000", type=base_local)
    args = parser.parse_args()
    try:
        resultado = main(args.base)
    except httpx2.ConnectError:
        print("No se pudo conectar al servicio local. Arranca el servicio offline.")
        resultado = False
    except httpx2.RequestError as exc:
        print("Fallo de transporte HTTP:", type(exc).__name__)
        resultado = False
    except (ValueError, AttributeError, TypeError):
        print("Respuesta de salud o contrato no interpretable.")
        resultado = False
    raise SystemExit(0 if resultado else 1)
