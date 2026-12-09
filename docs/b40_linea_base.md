# B40/L1 — Línea base E2E de Booking Core AI

Fuente: Skillnest 23528. Expectativas fijadas antes de ejecutar por HTTP en escenarios.py. 12 casos documentales/HTTP (seis categorías), más E-13 para evidenciar brecha RF-04/CA-05/06 de agenda aún no integrada. No forzar 9/12 del ejemplo. No cambiar código, prompt, corpus, recuperación ni contrato para hacer pasar la línea base; toda falla se clasifica después de ejecutar. CA-02 ya especifica 422 y el límite real es 2000, por lo que no introducimos una expectativa 400 conocida como errónea. El control negativo crea una copia del escenario E-01 en memoria.

La composición real usa POST /preguntar y POST /consulta, no GET ni query strings. Override literal compose.b40-offline.yaml y archivo explícito b40_offline.env impiden transferir la clave real y el upstream alternativo al contenedor. Se utiliza la imagen existente definida por Compose, reconstruida para incluir la extracción de construir_mensajes. No se lee ni modifica el índice vectorial; recuperación y generador de ensayo deterministas, corpus académico real ficticio. No hay agenda real ni conexión Gemini. El cliente solo envía preguntas sintéticas a loopback, no usa proxy del host, no sigue redirecciones y no imprime cuerpo ni error crudo. La repetición compara estado, motivos y huella JSON sin trace_id; verifica cabecera y unicidad dentro de cada corrida. Los tiempos son observaciones offline, no RNF-01 ni CA-07.

## Ejecución prevista (PowerShell desde raíz)

Verificar que no haya contenedores ajenos ocupando 8000/8080. No apagar servicios de trabajo ni intervenir VPN. Usar el venv existente.

```powershell
$py = '.\.local\venv-capstone\Scripts\python.exe'
& $py -c "import httpx2"
& $py -m pytest tests/parciales tests/test_gate2_servicio.py tests/test_api.py tests/test_ejecutar_escenarios_b40.py -q
$dc = @('compose','--env-file','practicas/u3_4/b40_offline.env','-f','compose.yaml','-f','compose.b40-offline.yaml')
docker @dc up -d --build --wait --wait-timeout 120
docker @dc ps
curl.exe -sS http://127.0.0.1:8080/salud
curl.exe -sS http://127.0.0.1:8000/salud
& $py ejecutar_escenarios.py --dos-veces --comparar-destinos
$LASTEXITCODE
& $py ejecutar_escenarios.py --control-negativo
$LASTEXITCODE
```

Línea base puede tener exit 1 legítimo (escenarios incumplidos). Si hay fallo de transporte, resolverlo antes de clasificar diferencias funcionales. Diagnosticar cada fallo por ID con `python ejecutar_escenarios.py --diagnosticar E-xx`, comparar con el corpus y el contrato. Control negativo: original E-01 pasa y copia falla solo por fragmento inexistente. No altera fuente.

Control de servicio detenido (solo composición académica):

```powershell
docker @dc stop interfaz
& $py ejecutar_escenarios.py
$LASTEXITCODE
docker @dc start interfaz
docker @dc up -d --wait --wait-timeout 120
& $py ejecutar_escenarios.py
$LASTEXITCODE
docker @dc down
git status --short
```

Esperado con interfaz detenida: 13/13 sin respuesta, continúa toda la suite, exit 1. Luego debe recuperar la misma línea base funcional, no exigir 13/13 aprobados. El curso también pide suite global previa; la regresión focal anterior no la sustituye. Ejecutarla en el entorno académico con credenciales ficticias y sin acceder a índice real si es viable; registrar fallas históricas aparte. No desconectar VPN.

## Evidencia

Pendiente de ejecución local: número de casos aprobados, igualdad entre caminos y repeticiones, diagnóstico de fallos, controles negativos, estado final. No se certifica Gate 3 ni CA-05/06 sin implementación. No se afirma ejecución de pruebas o Docker por publicación del código.
