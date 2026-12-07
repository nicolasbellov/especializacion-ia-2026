# Verificación cruzada del despliegue

Estado: **Autorrevisión diferida ejecutada; seis criterios PASA. Cierre académico sujeto a entrega y evaluación.**
Revisor: nicolasbellov (autor, autorrevisión)
Repositorio revisado: especializacion-ia-2026 (rama feature/modulo-3-booking-core-ai)
Commit revisado: 700e12e772f9786537e332705922358e0bd0ee33
Fecha: 2026-12-07
Modalidad: autorrevisión diferida declarada, mismo equipo Windows; no independiente.
Se siguió únicamente: README.md

## Resultado por criterio

- VC-1 (clon limpio): PASA - terminal nueva y clon en directorio inédito revision-u33-20261207-190414/booking-core-ai-revision; git clone --branch feature/modulo-3-booking-core-ai completó checkout de 273/273 archivos; git status --short sin salida; Compose v5.8.1; Get-NetTCPConnection para 8000,8080,8099 sin listeners reportados y docker ps -a sin contenedores. Nuevo venv Python 3.12; pip install -r requirements-dev.txt exitoso, pip check: No broken requirements found.
- VC-2 (configuración documentada): PASA - control de variables heredadas del README sin excepción; git check-ignore -v .env mostró .gitignore:7:.env; git ls-files -- .env sin salida; configuración offline usando --env-file .env.example, sin copiar credenciales ni índice real según procedimiento ejecutado; /salud confirmó modelo sin clave.
- VC-3 (arranque con un comando): PASA - docker compose --env-file .env.example config --quiet sin errores visibles y docker compose --env-file .env.example up -d --build --wait: Building 61.6s (27/27) FINISHED, dos imágenes Built, red Created y ambos contenedores Healthy; capas de build reutilizadas.
- VC-4 (servicios sanos y alcanzables): PASA - docker compose --env-file .env.example ps mostró dos servicios healthy, loopback 8000 y 8080; curl.exe a 127.0.0.1:8000/salud devolvió {"estado":"ok","entorno":"desarrollo","modelo":"sin clave"} y a 127.0.0.1:8080/salud devolvió {"estado":"ok","api":"http://api:8000"}.
- VC-5 (comportamiento verificable): PASA - cliente_externo.py http://127.0.0.1:8000: 15/15 casos; navegador 3/3: reprogramación HTTP 200 RESPONDIDA, fuente 03_reprogramacion.md, trace_id gate2-1945fb8a88594d60; pregunta vacía HTTP 422 entrada_invalida, campo pregunta; precio vigente real HTTP 200 SIN_EVIDENCIA, fuentes [], trace_id gate2-418b49235d0842e1. Ambas respuestas válidas en modo offline.
- VC-6 (sin secretos y apagado limpio): PASA - docker compose --env-file .env.example down eliminó dos contenedores y red; ps -a sin servicios. verificar_dockerfile.py: API 7/7 e interfaz 7/7; buscar_secretos.py: 5/5 por imagen; verificar_stack.py: 7/7 incluyendo STK-7 sin restos; verificar_imagen.py booking-core-ai:0.3: 6/6, UID 10001 y ausencia de .env/.git en /app; down y ps -a finales sin servicios.

## Hallazgos

Sin hallazgos.

No hubo atascos ni desviaciones funcionales dentro del procedimiento en el clon nuevo. Observación de preparación, anterior a la revisión: PowerShell no encontraba docker (PATH, solución ya documentada en Problemas frecuentes); una vez recuperado el CLI, el motor Linux no estaba disponible y se arrancó con docker desktop start. El README presupone Docker Engine operativo y no detalla su arranque. No se cambió el procedimiento ni el código para resolver fallos en el clon. Se conserva esta observación como mejora documental posible, no como fallo funcional del despliegue.

## Alcance y evidencias

- Más de un día desde la sesión del 03/12. Antes del clon, docker compose --env-file .env.example down --rmi all eliminó booking-core-ai:0.3 y booking-core-ai-interfaz:0.1; docker images confirmó que quedaron solo las versiones históricas 0.1/0.2 de la API y python:3.11-slim; docker ps -a vacío.
- El autor ejecutó los bloques del README vigente, reproducidos en el chat para facilitar la copia, y las consultas web prescritas (el ejemplo concreto de precio se formuló para el caso de abstención). No se inspeccionó el código para resolver atascos durante la ejecución en el clon; no se aporta esta prueba como revisión ciega ni independiente. La asistencia de preparación de Docker ocurrió antes del clon.
- Evidencia: salidas de terminal y tres capturas web proporcionadas por el estudiante el 07/12/2026; se transcriben los resultados en este registro, no se publican capturas ni logs íntegros. HEAD de la rama confirmado remotamente antes de la publicación; el clone siguió dicha rama, sin imprimir git rev-parse HEAD dentro del clon durante la revisión.
- ENT previo al registro: 6/7, ENT-6 únicamente pendiente, ENT-4 59 referencias, ENT-5 puertos 8000/8080, ENT-7 SEC 5/5 en ambas imágenes. Reejecución final tras publicar este registro aún no realizada.
- La cuenta pública identifica al autor; el nombre real debe informarse al evaluador en Skillnest o publicarse con autorización expresa del autor. Informar modalidad de autorrevisión y asistencia descrita al evaluador. El escáner SEC es heurístico. No se acredita Gemini real, CA-11 (cachés conservadas, sin medición integral) ni aprobación Gate 3.
