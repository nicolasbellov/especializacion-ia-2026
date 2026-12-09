"""B39/L3: cinco reglas de la actividad y comparación de entorno."""
import argparse
import ast
from pathlib import Path
import re
import sys

from verificar_defectos import RAIZ, cargar, ejecutar_pytest

PLAN = Path("docs/pruebas_parciales.md")
COLUMNAS = ["Componente", "Entrada", "Salida", "Doble", "Archivo", "Defecto introducido", "Detectado"]
PROHIBIDO = {
    r"^\s*(?:import|from)\s+(?:httpx|requests|socket|urllib|subprocess|docker)\b": "red/procesos/Docker",
    r"\bTestClient\b|\bservicio\.main\b|from servicio import .*\bmain\b": "aplicación HTTP",
    r"\bos\.environ\b|\bos\.getenv\b|dotenv": "entorno real",
}


def filas():
    tabla = []
    for linea in PLAN.read_text(encoding="utf-8").splitlines():
        if not linea.startswith("|"):
            continue
        c = [v.strip() for v in linea.strip().strip("|").split("|")]
        if c == COLUMNAS or set(c[0]) <= set("-: "):
            continue
        if len(c) != 7:
            raise ValueError("Fila sin siete columnas")
        tabla.append(dict(zip(COLUMNAS, c)))
    return tabla


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--comparar-entorno", action="store_true")
    args = p.parse_args()
    datos = cargar()
    esperados = {m["prueba"]: m for m in datos["defectos"]}
    pruebas = list(esperados)
    if args.comparar_entorno:
        a, fa = ejecutar_pytest(RAIZ, pruebas, clave=False)
        b, fb = ejecutar_pytest(RAIZ, pruebas, clave=True)
        print(f"Clave ausente: {a-len(fa)}/{a} PASS; clave ficticia: {b-len(fb)}/{b} PASS")
        print("Bloqueo de conexiones/DNS Python activo en ambas ejecuciones.")
        return int(a != b or bool(fa) or bool(fb))
    f = filas()
    paths = [r["Archivo"] for r in f]
    plan = len(f) >= 4 and len(paths) == len(set(paths)) and set(paths) == set(pruebas) and all(
        all(r[k] for k in COLUMNAS[:5]) and Path(r["Archivo"]).is_file() and
        r["Componente"] == esperados[r["Archivo"]]["componente"] for r in f
    )
    suficientes, aisladas = [], []
    for a in pruebas:
        texto = Path(a).read_text(encoding="utf-8")
        nombres = [n.name for n in ast.parse(texto).body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]
        if len(nombres) < 3 or not any(n.startswith("test_contrato") for n in nombres):
            suficientes.append(a)
        for i, linea in enumerate(texto.splitlines(), 1):
            for patron, motivo in PROHIBIDO.items():
                if re.search(patron, linea):
                    aisladas.append(f"{a}:{i} {motivo}")
    # Cada archivo se ejecuta por separado como exige la actividad.
    total, fallos = 0, []
    for a in pruebas:
        n, errores = ejecutar_pytest(RAIZ, [a])
        total += n
        fallos.extend(f"{a}::{e}" for e in errores)
    pendientes = [r["Componente"] for r in f if not r["Defecto introducido"] or r["Detectado"].lower() not in ("si", "sí")]
    reglas = [
        ("PAR-1", plan, f"{len(f)} componentes y archivos" if plan else "plan incompleto"),
        ("PAR-2", not suficientes, f"{len(pruebas)} archivos con 3+ pruebas y contrato" if not suficientes else str(suficientes)),
        ("PAR-3", not aisladas, "sin patrones prohibidos; bloqueo de red Python en ejecución" if not aisladas else str(aisladas)),
        ("PAR-4", not fallos, f"pasan {total-len(fallos)}/{total} pruebas" if not fallos else str(fallos)),
        ("PAR-5", plan and not pendientes, f"{len(f)} defectos documentados como detectados" if not pendientes else "pendientes: " + ", ".join(pendientes)),
    ]
    for id_, ok, detalle in reglas:
        print(f"{'PASA' if ok else 'FALLA'} {id_} -> {detalle}")
    n = sum(ok for _, ok, _ in reglas)
    print(f"{n} de 5 comprobaciones cumplidas")
    return 0 if n == 5 else 1


if __name__ == "__main__":
    sys.exit(main())
