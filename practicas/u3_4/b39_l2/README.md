# B39/L2 — Diagnóstico en vivo y guardias

Fuente Skillnest 23526. Se reutiliza la cadena aislada B39/L1 sin modificarla. Se reproduce D5 por selección de recuperador de laboratorio, no editando el código real. La composición separada usa API 8019 e interfaz 8089 (loopback), red propia, POST /consulta y POST /preguntar; no usa credenciales, Gemini, Chroma ni reservas. Se construye una imagen mínima compartida. El traceback sin guardia es exclusivamente didáctico y no se copia al servicio real. Los modos son defecto, corregido, guardia-defecto y guardia (por defecto). Pydantic 2.14.0 es el pin existente del Capstone, no el 2.13.3 del ejemplo. La guardia valida estrictamente y no convierte la salida; oculta claves arbitrarias y valores. Son nueve pruebas nuevas (cinco del ejemplo y cuatro complementarias), además de 19 de L1. No son las 24 del ejemplo.

Desde raíz en PowerShell, con Docker operativo, puertos 8019 y 8089 libres y venv existente:

```powershell
$py = '.\.local\venv-capstone\Scripts\python.exe'
$lab = 'practicas/u3_4/b39_l2'
$dc = @('compose','--env-file',"$lab/laboratorio.env",'-f',"$lab/compose.yaml")
$body = '{"pregunta":"Cual es el plazo para devolver?"}'
& $py -c "import pydantic; print(pydantic.VERSION)"
$env:B39_MODO = 'defecto'
docker @dc up -d --build --wait
curl.exe -sS http://127.0.0.1:8089/salud
curl.exe -sS http://127.0.0.1:8019/salud
$body | curl.exe -sS -i -H 'Content-Type: application/json' --data-binary '@-' http://127.0.0.1:8089/preguntar
$body | curl.exe -sS -i -H 'Content-Type: application/json' --data-binary '@-' http://127.0.0.1:8019/consulta
docker @dc logs --no-log-prefix api
& $py -m practicas.u3_4.b39_l2.diagnostico --modo defecto
& $py -m practicas.u3_4.b39_l2.diagnosticar_d5
```

Esperado: salud ok, 500 genérico por ambos caminos, traceback KeyError texto, diagnóstico muestra contenido/fuente, pruebas D5 3 recuperador + 3 cadena + 1 HTTP didáctico; reversión temporal 22/22. Los healthchecks solo prueban proceso local; el doble camino prueba el proxy.

```powershell
$env:B39_MODO = 'corregido'
& $py -m practicas.u3_4.b39_l2.diagnostico --modo corregido
& $py -m pytest practicas/u3_4/b39_l1/tests/parciales practicas/u3_4/b39_l2/tests -q
docker @dc up -d --wait
$body | curl.exe -sS -i -H 'Content-Type: application/json' --data-binary '@-' http://127.0.0.1:8089/preguntar

$env:B39_MODO = 'guardia-defecto'
docker @dc up -d --wait
$body | curl.exe -sS -i -H 'Content-Type: application/json' --data-binary '@-' http://127.0.0.1:8089/preguntar
docker @dc logs --no-log-prefix api
& $py -m practicas.u3_4.b39_l2.diagnostico --modo guardia-defecto

$env:B39_MODO = 'guardia'
docker @dc up -d --wait
$body | curl.exe -sS -i -H 'Content-Type: application/json' --data-binary '@-' http://127.0.0.1:8089/preguntar
docker @dc down
Remove-Item Env:B39_MODO -ErrorAction SilentlyContinue
& $py -m pytest tests/test_api.py -q
git status --short
```

Esperado: cuatro pasos ok al corregir, 28/28 parciales/par/cadena y guardias, HTTP 200 y fuente; guardia-defecto 500 genérico con log que nombra recuperar y campos, sin KeyError; guardia corregida 200. 15 casos reales preexistentes sin regresión. No son evidencias ejecutadas aún. Si falla un paso de Docker, detenerse y compartir salida; limpiar únicamente esta composición. Las recreaciones por cambio de modo reutilizan la misma imagen (no hay edición del código). No se afirma suite global aprobada.

## Nota de diagnóstico (hipótesis a confirmar localmente)

- Síntoma: 500 error_interno por interfaz y API del laboratorio.
- Dónde se rompe: recuperar entrega contenido; construir_prompt espera texto.
- Causa: renombre incompatible con el contrato.
- Arreglo: seleccionar el productor conforme al contrato (texto), no alterar consumidor.
- Prevención: exigir() antes del consumidor y pruebas de contrato.

Actualizar el checkpoint con evidencia real al concluir. No trasladar el traceback didáctico al servicio real.
