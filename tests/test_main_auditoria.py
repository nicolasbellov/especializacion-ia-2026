"""Regresión del lanzador y fidelidad de la matriz Markdown."""
import contextlib
import io
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import main

ROOT = Path(__file__).resolve().parents[1]


class TestAuditoria(unittest.TestCase):
    def test_default_delega_ensayo(self):
        ensayo = Mock(return_value=0)
        with patch.dict(sys.modules, {"ensayo_gate2": SimpleNamespace(main=ensayo)}):
            self.assertEqual(main.main([]), 0)
        ensayo.assert_called_once_with()

    def test_gate2_delega_ensayo(self):
        ensayo = Mock(return_value=0)
        with patch.dict(sys.modules, {"ensayo_gate2": SimpleNamespace(main=ensayo)}):
            self.assertEqual(main.main(["gate2"]), 0)
        ensayo.assert_called_once_with()

    def test_ayuda_sin_ejecutar(self):
        ensayo = Mock()
        with patch.dict(sys.modules, {"ensayo_gate2": SimpleNamespace(main=ensayo)}):
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as exc:
                main.main(["--help"])
        self.assertEqual(exc.exception.code, 0)
        ensayo.assert_not_called()

    def test_rechaza_modo_real(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exc:
            main.main(["--modo", "real"])
        self.assertEqual(exc.exception.code, 2)

    def test_error_sin_exponer_detalle(self):
        ensayo = Mock(side_effect=RuntimeError("DATO_FICTICIO_NO_PUBLICAR"))
        salida = io.StringIO()
        with patch.dict(sys.modules, {"ensayo_gate2": SimpleNamespace(main=ensayo)}):
            with contextlib.redirect_stderr(salida):
                self.assertEqual(main.main([]), 1)
        self.assertNotIn("DATO_FICTICIO_NO_PUBLICAR", salida.getvalue())

    def test_matriz_seis_filas_fieles(self):
        datos = json.loads((ROOT / "data/matriz_riesgos_gate2.json").read_text(encoding="utf-8"))
        texto = (ROOT / "docs/matriz_riesgos_gate2_historica.md").read_text(encoding="utf-8")
        filas = [line.split("|")[1:-1] for line in texto.splitlines() if line.startswith("| BC-")]
        self.assertEqual(len(filas), len(datos["riesgos"]))
        for fila, riesgo in zip(filas, datos["riesgos"]):
            p, i = riesgo["probabilidad"], riesgo["impacto"]
            n = p * i
            nivel = "CRÍTICO" if n >= 15 else "ALTO" if n >= 9 else "MEDIO" if n >= 4 else "BAJO"
            self.assertEqual([v.strip() for v in fila[:6]],
                             [riesgo["id"], riesgo["riesgo"], str(p), str(i), str(n), nivel])
            self.assertEqual(fila[6].strip(), riesgo["mitigacion_existente"])
            self.assertEqual(fila[7].strip(), riesgo["mitigacion_pendiente"])


if __name__ == "__main__":
    unittest.main()
