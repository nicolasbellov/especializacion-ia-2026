# Cierre técnico B44/L3 — README y prueba en frío

Fecha: 2026-12-11 (Chile). Repositorio: nicolasbellov/especializacion-ia-2026, rama feature/modulo-3-booking-core-ai.

Este documento consolida resultados observados en las salidas de consola aportadas por el estudiante; no sustituye los registros automáticos originales ni constituye revisión independiente.

## Versiones verificadas

- RED: dc862bcfc07b75aa8e553cac9b51ab32379befca.
- GREEN (README, verificador, prueba en frío y pruebas focales): 99e365a6dfc24da6793b32a7b85c59e9a4e6c834.
- Contrapruebas ejecutadas desde 1642634b07df0eded87c6a0218ff25fe9137cbe9, sobre copia del commit GREEN.

## Resultados

| Comprobación | Resultado |
|---|---|
| Contador sobre README anterior | 11 fricciones, 9 secciones, 3 secciones faltantes, exit 1 |
| README anterior | 2/8, exit 1 |
| README mínimo | 1/8, exit 1 |
| Pruebas focales | 15 aprobadas, 0,49 s |
| Contador GREEN | README.md tiene las 9 secciones del diario, exit 0 |
| README GREEN | 8/8, exit 0; 10 secciones, 7 variables, 21 referencias de comandos, 33 rutas, puertos 8000/8080, Python de imágenes 3.11 |
| Suite global en entorno habitual | 662 passed, 3 skipped, 92 subtests passed, 78,71 s; JUnit 665, 0 fallos, 0 errores, 3 omitidos; 0 intentos externos Python observados |
| FRIO RED | 377 archivos; FRIO-1 pasa, FRIO-2 falla, 1/5 con 2 ejecutados, exit 1 |
| FRIO GREEN | 378 archivos; venv nuevo, tres comandos de instalación, pip check correcto; 5/5, exit 0 |
| Suite en frío | 662 passed, 3 skipped, 1 warning, 92 subtests passed, 73,96 s; JUnit 665, 0 fallos, 0 errores, 3 omitidos; 0 intentos externos Python observados |
| Consulta en frío | Contrato documental válido; 0 intentos externos Python observados |
| Contrapruebas | 5/5 detectadas, cinco restauraciones 7/7; exit 0 |

## Contrapruebas ejecutadas

| Mutación | Detección observada | Restauración |
|---|---|---|
| M1 variable REGION | README-2: variable leída sin declaración ni documentación | 7/7 |
| M2 comando roto | README-3: no existe verificar_suite_global.py | 7/7 |
| M3 puerto cambiado | README-5: 8080 ya no coincide; 9090 sin documentar | 7/7 |
| M4 secreto sintético | README-6: línea 188, clave y valor de secreto; sin imprimir valor | 7/7 |
| M5 Python de imagen | README-7: imágenes 3.11 y 3.12 frente a declaración 3.11 | 7/7 |

La copia temporal fue eliminada. HEAD original y estado Git permanecieron intactos; verificar_tuning.py sigue sin seguimiento. No se volvió a ejecutar la suite global para estas mutaciones estáticas.

## Alcance y limitaciones

La prueba en frío se ejecutó en Windows con descarga de dependencias, no con Docker. El puerto 8000 estaba ocupado por el stack propio; se validó su identidad, se detuvieron temporalmente los dos servicios y se restauraron ambos healthy. El error previo de plantilla Go de docker inspect en PowerShell fue del procedimiento, no de la aplicación. El warning de OpenTelemetry no bloqueó la suite. Los dos entornos acreditaron el mismo commit; no sumar las dos corridas como pruebas distintas. Las tres pruebas reales siguen omitidas. No se acredita aislamiento nativo de red, CA-07..11, operación productiva ni transferencia humana independiente. No se ejecutaron Gemini ni Chroma reales por HTTP. Tiempo efectivo de estudio no informado.

## Entrega

Los entregables exigidos están versionados: README.md, verificar_readme.py, probar_en_frio.py, tests/parciales/test_readme.py. Se añade verificar_contrapruebas_readme.py. El cierre técnico está completo; no se afirma entrega ni calificación institucional sin evidencia del estudiante. Siguiente B45/L1: documentación de endpoints con ejemplos reales.
