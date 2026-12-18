# Registros

Salidas completas, sin editar, de lo que resume [../certificacion.md](../certificacion.md).

| Archivo | Qué es | Sobre qué commit |
|---|---|---|
| [clon_limpio.txt](clon_limpio.txt) | Instalación desde un clon limpio: construcción sin caché, arranque, verificador, pruebas, restauración, puertos e imágenes | `b4678f4` (aplicación `665c992`) |
| [verificadores_version.txt](verificadores_version.txt) | Qué commit se verificó y qué cambia respecto de la aplicación y del candidato | `558eec1` |
| [verificadores_suite.txt](verificadores_suite.txt) | `python verificar_suite_global.py` | `558eec1` |
| [verificadores_secretos.txt](verificadores_secretos.txt) | `python buscar_secretos.py --sin-imagen` | `558eec1` |
| [verificadores_registro.txt](verificadores_registro.txt) | `python verificar_registro.py` | `558eec1` |
| [verificadores_gate3.txt](verificadores_gate3.txt) | `python verificar_gate3.py --con-docker --escribir`; su informe es [../gate3_release.md](../gate3_release.md) | `558eec1` |
| [gitleaks.txt](gitleaks.txt) | gitleaks 8.30.1 sobre `gate3_academico/` y `docs/gate3_academico/` | `558eec1` |

`558eec1` es el commit que agregó las evidencias de esta carpeta, salvo estos registros. Entre él y la aplicación (`665c992`) solo cambian archivos bajo `docs/`. Los registros de la certificación desde un clon limpio son anteriores: se tomaron sobre `b4678f4`, que tiene la misma aplicación.

El verificador del Gate se ejecutó con `--escribir` para obtener su informe; el archivo que escribe (`docs/gate3.md`) se copió como `gate3_release.md` y el original, que es el informe histórico del candidato, se restauró sin cambios.
