"""Reproduce la progresión oficial sobre la réplica aislada, sin Gemini ni Docker."""
import argparse
from pathlib import Path
import socket
import threading
import time
from ejecutar_matriz import abrir_cliente, ejecutar, imprimir, resumen, huella, escribir_registro
from matriz_modelo import fase, NFD_ENVIO
from practicas.u3_5.modelo_soporte import crear_app, recuperar

def comprobar(condicion, mensaje):
    if not condicion:
        raise AssertionError(mensaje)

def comprobar_fallas(resultados, ids):
    comprobar([r["id"] for r in resultados if r["resultado"] == "FALLA"] == ids,
              f"Fallas inesperadas; se esperaban {ids}")

def corrida(nombre, corregido, fallas):
    print(f"\nFASE {nombre}")
    matriz = fase(nombre)
    with abrir_cliente(app=crear_app(corregido)) as c:
        resultados = ejecutar(c, matriz)
    imprimir(resultados)
    comprobar_fallas(resultados, fallas)
    return resultados

def reproducciones():
    suelta = "Cuanto tarda el envi\u0301o?"
    unida = "Cuanto tarda el env\u00edo?"
    comprobar(suelta != unida, "Fixture Unicode perdió la diferencia")
    with abrir_cliente(app=crear_app(False)) as c:
        for id_, metodo, ruta, cuerpo, estado, esperado in [
            ("MP-09", "GET", "/envios/ped-1001", None, 422, "pedido_id"),
            ("MP-07 NFD", "POST", "/consultas", NFD_ENVIO, 200, "No encuentro"),
            ("MP-07 NFC", "POST", "/consultas", "¿Cuánto tarda el envío?", 200, "5 dias habiles"),
            ("MP-08", "POST", "/consultas", "¿Como envio una reclamacion?", 200, "5 dias habiles"),
            ("MP-08 control", "POST", "/consultas", "¿Como presento una reclamacion?", 200, "No encuentro"),
        ]:
            r = c.request(metodo, ruta, **({"json": {"pregunta": cuerpo}} if cuerpo is not None else {}))
            comprobar(r.status_code == estado and esperado in r.text, f"Reproducción {id_}")
            print(f"REPRO {id_}: HTTP {r.status_code}, esperado observado")
    comprobar(recuperar(suelta, False) == [] and bool(recuperar(unida, False)), "RED Unicode no detectado")
    print("RED componente: NFD sin documentos y NFC con documentos")
    comprobar(recuperar(suelta, True) == recuperar(unida, True) != [], "GREEN Unicode no confirmado")
    print("GREEN componente: NFD y NFC equivalentes, con documentos")

def prueba_red(matriz):
    """Loopback efímero: no toca los puertos 8000/8080 ni procesos existentes."""
    import uvicorn
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
        # Puerto reservado, aún sin escuchar: fallo real de transporte.
        with abrir_cliente(url) as c:
            caida = ejecutar(c, matriz)
        imprimir(caida)
        comprobar(all(r["estado"] == 0 and r["resultado"] == "FALLA" for r in caida),
                  "No se comprobó la falla de entorno")
        print("ENTORNO: 9/9 sin respuesta, no defectos")
        sock.listen(128)
        server = uvicorn.Server(uvicorn.Config(crear_app(True), log_level="error", access_log=False,
                                              lifespan="off"))
        hilo = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        hilo.start()
        try:
            fin = time.monotonic() + 15
            while not server.started and hilo.is_alive() and time.monotonic() < fin:
                time.sleep(.05)
            comprobar(server.started, "Réplica no arrancó")
            with abrir_cliente(url) as c:
                resultados = ejecutar(c, matriz)
            imprimir(resultados)
            comprobar_fallas(resultados, ["MP-08"])
            print("ENTORNO RECUPERADO: 8/9 por HTTP loopback")
        finally:
            server.should_exit = True
            hilo.join(timeout=15)
            comprobar(not hilo.is_alive(), "Servidor académico no se detuvo")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--red", action="store_true")
    p.add_argument("--escribir", action="store_true")
    a = p.parse_args()
    inicial = corrida("inicial", False, ["MP-07", "MP-08", "MP-09"])
    reproducciones()
    expectativa = corrida("expectativa", False, ["MP-07", "MP-08"])
    corregida = corrida("corregida", True, ["MP-08"])
    final = corrida("final", True, ["MP-08"])
    matriz = fase("final")
    comprobar([resumen(r) for r in (inicial, expectativa, corregida, final)] ==
              [(6, 9), (7, 9), (8, 9), (8, 9)], "Progresión incorrecta")
    comprobar(final[7]["hallazgo"]["clasificacion"] == "limitacion", "Falta declarar limitación")
    if a.red:
        prueba_red(matriz)
    if a.escribir:
        ruta = Path("docs/matriz_modelo.md")
        escribir_registro(final, matriz, ruta)
        comprobar(f"Huella de la matriz: {huella(matriz)}" in ruta.read_text(encoding="utf-8"),
                  "Huella no coincide")
        print(f"Registro escrito: {ruta}; huella {huella(matriz)}")
    print("B42/L2 RÉPLICA: progresión y clasificaciones verificadas")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
