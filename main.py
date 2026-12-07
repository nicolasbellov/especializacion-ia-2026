"""Punto de entrada de auditoría académica; sin Gemini real por defecto."""
import argparse
import sys


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Booking Core AI: demostración Gate 2 con modelos simulados.")
    parser.add_argument("accion", nargs="?", choices=("demo", "gate2"),
                        default="demo", help="Ejecuta el ensayo Gate 2 offline.")
    parser.parse_args(argv)
    try:
        from ensayo_gate2 import main as ensayo
        return ensayo()
    except Exception as exc:
        print(f"ERROR auditoría: {type(exc).__name__}.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
