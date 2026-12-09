"""Confirma D5 usando las pruebas de L1 en una copia temporal."""
from practicas.u3_4.b39_l1.verificar_defectos import LAB, ejecutar_suite


def main():
    original = (LAB / "cadena_b39.py").read_text(encoding="utf-8")
    antes = '"texto": e["texto"]'
    assert original.count(antes) == 1
    fallos = ejecutar_suite(original.replace(antes, '"contenido": e["texto"]', 1), "D5")
    for archivo in sorted(set(fallos)):
        print(f"{archivo}: {fallos.count(archivo)} fallos")
    esperado = {"test_b39_recuperar": 3, "test_b39_cadena": 3, "test_b39_http": 1}
    observado = {f.rsplit(".", 1)[-1]: fallos.count(f) for f in set(fallos)}
    if observado != esperado:
        return 1
    return int(bool(ejecutar_suite(original, "REVERSION D5")))


if __name__ == "__main__":
    raise SystemExit(main())
