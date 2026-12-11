# Booking Core AI — Especialización IA 2026

Asistente académico para consultas sobre políticas de una barbería ficticia, con fuentes documentales y abstención cuando no hay evidencia.
Expone FastAPI (0.4.0) y una interfaz web; permite consultar una agenda sintética de solo lectura, sin reservar, cancelar ni consultar datos reales.
La demostración reproducible usa recuperación léxica y generación simulada, sin Gemini ni Chroma reales por HTTP; no es una solución productiva.

Operaciones de la API: GET /salud, POST /consulta (JSON con campo pregunta, texto de 1 a 2000 caracteres después de recortar espacios, sin campos extra).
La interfaz sirve GET / y GET /salud; POST /preguntar reenvía JSON a la API. Swagger y OpenAPI describen el contrato de la API.

## Requisitos

- Git; Docker con Compose para el stack de dos servicios. Comprueba con git --version y docker compose version.
- Python 3.11 (imagen) en ambos Dockerfile; Python 3.12.8 en el host Windows de referencia para pruebas e instalación sin Docker. Python 3.12 en el host es la versión recomendada; macOS/Linux son adaptaciones aún no acreditadas.
- Acceso al índice de paquetes Python y, para Docker, a imágenes base y dependencias. No se necesita una clave de IA para el laboratorio.
- Puertos 8000 (API) y 8080 (interfaz) libres. Antes de iniciar, comprobar procesos propios con Get-NetTCPConnection -LocalPort 8000,8080 en PowerShell, o lsof -nP -iTCP:8000 -iTCP:8080 en macOS/Linux. No detener servicios ajenos.

## Instalación para desarrollo

Desde la carpeta donde quieres guardar el proyecto, clona la rama con Git:

~~~
git clone --branch feature/modulo-3-booking-core-ai https://github.com/nicolasbellov/especializacion-ia-2026.git booking-core-ai
cd booking-core-ai
~~~

Desde la raíz, con Python 3.12 seleccionado (comprueba python --version; en Windows puedes seleccionar py -3.12 para crear el entorno, y en macOS/Linux python3.12 si python no existe), ejecuta los pasos del siguiente bloque en orden. Crea un entorno nuevo, actívalo antes de instalar: en PowerShell, ejecuta .\.venv\Scripts\Activate.ps1; en macOS/Linux, source .venv/bin/activate. Si PowerShell impide la activación, usa directamente .venv\Scripts\python.exe para los comandos posteriores o CMD. En macOS/Linux el intérprete directo es .venv/bin/python. La prueba en frío interpreta el primer comando con su Python de referencia y los demás con el intérprete del entorno recién creado.

~~~bash
python -m venv .venv
python -m pip install -r requirements-dev.txt
python -m pip check
~~~

Resultado: entorno aislado y pip check sin dependencias rotas. [Dependencias de desarrollo](requirements-dev.txt) incorpora las de [ejecución](requirements-runtime.txt) y añade pytest y httpx2. El entorno no se versiona. No reutilizar uno con paquetes instalados si se está evaluando una instalación limpia.

## Configuración

Para el laboratorio no copies un archivo .env ni un índice existente. La plantilla [de entorno](.env.example) declara las variables locales; Docker usa [el override offline](compose.b40-offline.yaml) y [su archivo de entorno](practicas/u3_4/b40_offline.env). Los valores del proceso tienen precedencia sobre un archivo de entorno en Compose; el override fija los valores finales del servicio.

- `GEMINI_API_KEY` (secreto): vacía por omisión; no hace falta en offline. Solo proporcionar mediante el entorno del proceso en ensayos reales autorizados. Nunca publicar el valor.
- `GEMINI_MODEL` (configuración): identificador de Gemini, por omisión gemini-3.5-flash-lite en el código local. No se utiliza en offline; Compose base no lo propaga explícitamente.
- `ENTORNO` (configuración): desarrollo por omisión; produccion es una opción de configuración, no una acreditación productiva.
- `BOOKING_CORE_MODO` (configuración): offline por omisión; real exige prerrequisitos locales. El override fuerza offline.
- `PERMITIR_RESPALDO` (configuración): 0 por omisión; 1 permite respaldo solo en desarrollo ante prerrequisitos ausentes de la cadena real. El override lo fija a 0.
- `API_URL` (configuración): destino interno de la interfaz, http://api:8000 por omisión; inyectado por Compose, no declarado en la plantilla local.
- `BOOKING_CORE_API_URL` (configuración): interpolación opcional de Compose base para cambiar el destino interno; por omisión http://api:8000. El override offline lo fija al destino normal.

La API en Python se inicia solo en una terminal de laboratorio sin credenciales ni variables de proveedor heredadas, con modo offline explícito y respaldo apagado. En PowerShell prepara la sesión:

~~~powershell
Remove-Item Env:GEMINI_API_KEY -ErrorAction SilentlyContinue
$env:BOOKING_CORE_MODO = "offline"
$env:ENTORNO = "desarrollo"
$env:PERMITIR_RESPALDO = "0"
$env:PYTHON_DOTENV_DISABLED = "1"
~~~

En macOS/Linux usa:

~~~bash
unset GEMINI_API_KEY
export BOOKING_CORE_MODO=offline ENTORNO=desarrollo PERMITIR_RESPALDO=0 PYTHON_DOTENV_DISABLED=1
~~~

No habilites modo real para corregir un error offline. Véase [política de respaldo](docs/respaldos.md).

## Cómo arrancar

**Solo API, sin Docker**: desde raíz, con el entorno Python de desarrollo activo y la configuración offline anterior, ejecuta:

~~~bash
python -m uvicorn servicio.main:app --host 127.0.0.1 --port 8000 --no-access-log
~~~

Debe iniciar Uvicorn en loopback. Deja esa terminal abierta; usa otra para comprobar. No arranques simultáneamente el stack Docker.

**API e interfaz mediante Docker**: desde raíz, en terminal sin variables COMPOSE_* heredadas, usa el archivo y override explícitos, sin copiar secretos ni índices. Comprueba que no exista una composición previa propia con los mismos puertos; no detener ninguna ajena.

~~~bash
docker compose --env-file practicas/u3_4/b40_offline.env -f compose.yaml -f compose.b40-offline.yaml config --quiet
docker compose --env-file practicas/u3_4/b40_offline.env -f compose.yaml -f compose.b40-offline.yaml up -d --build --wait
~~~

Resultado: api e interfaz healthy; imagen API booking-core-ai:0.4 e interfaz booking-core-ai-interfaz:0.1. API http://127.0.0.1:8000/docs; interfaz http://127.0.0.1:8080. Ambas publicadas solo en loopback; Compose espera la salud de la API antes de iniciar la interfaz.

## Cómo comprobar que funciona

Consulta la [referencia de la API generada](docs/api.md) para el contrato OpenAPI, ejemplos HTTP ejecutados y errores. Para comprobar que sigue vigente, ejecuta desde la raíz con el entorno de desarrollo activo:

~~~bash
python generar_api_md.py --comprobar
~~~

Si se detecta un desfase, revisa primero el cambio del servicio y regenera con el mismo script sin argumentos. No edites el documento a mano.

Desde otra terminal:

~~~bash
curl http://127.0.0.1:8000/salud
~~~

En Windows PowerShell usa curl.exe en lugar de curl. Espera HTTP 200 y los campos estado ok, modelo_activo simulado, entorno desarrollo y modelo sin clave. Sin clave es normal en offline; salud no certifica conexión con Gemini.

Para comprobar una consulta documental por HTTP, abre Swagger en http://127.0.0.1:8000/docs, selecciona POST /consulta, pulsa Try it out y usa el cuerpo:

~~~json
{"pregunta":"¿Qué verificaciones y confirmación se requieren para modificar una cita?"}
~~~

Esperado: HTTP 200, estado RESPONDIDA, modo offline, fuente 03_reprogramacion.md y trace_id no vacío, igual al encabezado X-Trace-ID.
Una pregunta vacía devuelve HTTP 422 con código entrada_invalida; una consulta por precio real devuelve HTTP 200 SIN_EVIDENCIA y fuentes vacías.
Para agenda ficticia, pregunta «¿Qué horas ficticias hay para DEMO-CORTE el 2030-01-15?»; espera HTTP 200 AGENDA_SIMULADA, horarios 10:00 y 11:00, simulado true. No son franjas reales.
Si usas Docker, comprueba además http://127.0.0.1:8080/salud y pregunta lo mismo en http://127.0.0.1:8080; el proxy debe conservar el resultado HTTP. Para la salud local de la interfaz espera estado ok y api http://api:8000; no es prueba de conectividad upstream.

## Pruebas

Desde raíz, con el entorno virtual activo y cambios versionados guardados, ejecuta la suite completa protegida:

~~~bash
python verificar_suite_global.py
~~~

Resultado esperado: SUITE GLOBAL OFFLINE: APROBADA y exit 0; imprime el número real de pruebas y subtests, fallos, omisiones deliberadas y contador de intentos externos Python. Las tres pruebas de contratos reales opt-in permanecen omitidas. La copia Git excluye archivos locales y usa credenciales ficticias de prueba; la guardia no equivale a aislamiento nativo de red.

Para documentación:

~~~bash
python contar_friccion.py --readme README.md
python verificar_readme.py
python probar_en_frio.py
~~~

Esperados: diario cubierto, ocho reglas cumplidas y cinco pasos en frío cumplidos, todos exit 0. La segunda y tercera comprobaciones ejecutan la suite protegida; la tercera crea clon y entorno virtual nuevos e instala dependencias, luego arranca solo la API y consulta por HTTP local. No ejecuta Docker ni acredita CA-11. Guarda todo en Git antes de la prueba en frío. Deja libre el puerto 8000 y detén únicamente tus instancias del proyecto.

Evidencia histórica fechada: [registro de ejecución](docs/registro_ejecucion.md), [matriz funcional](docs/matriz_pruebas.md), [matriz de riesgos](docs/matriz_riesgos.md). Las cifras de esas corridas no son una promesa de resultados futuros.

## Cómo detener

Para Uvicorn iniciado manualmente, Ctrl+C en su terminal y comprueba que ya no escucha. Para Docker, desde raíz:

~~~bash
docker compose --env-file practicas/u3_4/b40_offline.env -f compose.yaml -f compose.b40-offline.yaml down
docker compose --env-file practicas/u3_4/b40_offline.env -f compose.yaml -f compose.b40-offline.yaml ps -a
~~~

Esperado: contenedores y red propios eliminados; ningún servicio restante en ps -a. Se conservan imágenes. No uses prune global ni borres índices o datos ajenos.

## Decisiones técnicas

- **Cadena offline determinista:** recuperación léxica y generador simulado para reproducir pruebas sin proveedor. Costo: no representa relevancia semántica ni calidad/latencia reales.
- **Agenda sintética separada:** enrutamiento previo al motor documental para no confundir políticas con disponibilidad. Costo: solo admite el formato y fixture declarados; no realiza reservas.
- **Validación en los bordes:** Pydantic y errores estructurados, trazas correlacionables y defensa de entrada, contexto y salida. Costo: reglas de seguridad acotadas y abstenciones posibles; no garantía integral.
- **Respaldo explícito:** sustituye la cadena real completa solo si se autoriza en desarrollo ante prerrequisitos faltantes. Costo: sin autorización responde 503; no es recuperación indiscriminada de errores del proveedor.
- **Dos contenedores:** interfaz sin acceso directo al modelo; API concentra lógica. Costo: un salto HTTP adicional y posibilidad de indisponibilidad del upstream.
- **Evidencia versionada:** scripts y registros conservan alcance y commit. Costo: requieren regeneración cuando cambian los componentes y revisión humana para evaluar significado.

## Limitaciones conocidas

- Prototipo académico, datos ficticios; no conexión productiva, reserva, cancelación ni disponibilidad real. Sin validación HTTP real de Gemini/Chroma. [Ficha funcional](docs/ficha_diseno_funcional.md).
- Controles léxicos y de cifras no garantizan fundamentación semántica. A-07, H-04 y H-05 son límites documentados; los riesgos residuales no están aceptados para producción. [Matriz de riesgos](docs/matriz_riesgos.md) y [registro de alucinaciones](docs/registro_alucinaciones.md).
- MP-08 corresponde exclusivamente a la réplica de soporte, no a un defecto acreditado del Capstone. [Matriz modelo](docs/matriz_modelo.md).
- CA-07 a CA-11 pendientes según el último registro: latencia real, privacidad integral de registros, pertinencia con revisión humana, trazabilidad completa e instalación limpia cronometrada con Docker. La prueba en frío Python no sustituye estas evidencias.
- El escaneo de secretos y la guardia Python son controles acotados; no certifican historial, capas completas de imagen o aislamiento nativo. La revisión humana independiente de esta versión queda pendiente.

## Estructura del repositorio

- `servicio/`: API, contratos, selección de cadena, agenda y lógica HTTP.
- `interfaz/`: página web, proxy y contenedor.
- `gate2/` y `src/`: motor RAG y componentes reutilizados.
- `data/corpus_b24_l3/` y `prompts/booking_core_ai/`: corpus y prompts académicos.
- `tests/`: pruebas parciales, funcionales y regresiones.
- `docs/`: diseño, matrices, registros y checkpoint.
- `practicas/` y `modulos/`: laboratorios y evolución académica.
- `compose.yaml`, `Dockerfile`, `interfaz/Dockerfile`: empaquetado y composición.
- `verificar_readme.py`, `probar_en_frio.py`, `verificar_suite_global.py`: validación documental y funcional.

## Problemas frecuentes

| Síntoma | Diagnóstico y recuperación |
|---|---|
| No module named pytest o falta httpx2 | Instala requirements-dev.txt con el intérprete del venv, no solo las dependencias runtime. Ejecuta pip check. |
| Puerto ocupado (WinError 10048 o address already in use) | Identifica el listener; detén solo tu proceso autorizado o usa otro entorno aislado. La prueba en frío requiere 8000 libre. |
| Salud sin clave | Normal en modo offline; no añadas credenciales. |
| HTTP 422 | Comprueba cabecera Content-Type application/json y campo pregunta; no envíes campos extra. |
| HTTP 200 SIN_EVIDENCIA | Abstención funcional, no éxito de generación. Consulta los límites y usa datos ficticios. |
| HTTP 502 en interfaz | API inaccesible; revisa estado de ambos servicios y destino interno http://api:8000. No compartas logs sensibles. |
| HTTP 503 | Cadena real sin prerrequisitos y respaldo no autorizado; vuelve al procedimiento offline para esta actividad. |
| Prueba en frío no encuentra dependencias o instrucciones | Verifica rama, commit y archivos versionados; el clon no recibe archivos locales ni cambios sin commit. |
| Docker no arranca | Comprueba docker compose version, puertos y acceso a imágenes; no uses configuración resuelta con secretos. |

## Historial académico y evidencias

El [README anterior íntegro (U3.3 y Gates 1/2)](https://github.com/nicolasbellov/especializacion-ia-2026/blob/dc862bcfc07b75aa8e553cac9b51ab32379befca/README.md) se conserva en su commit, con instrucciones históricas que no deben confundirse con las vigentes. No se modifican entregas fijadas por SHA.
[Gate 2](docs/U2_8_GATE2_CORE_ENTREGA.md), [entrega U3.4](docs/entrega_core_u34.md), [revisión U3.3 histórica](docs/verificacion_cruzada.md), [diario de fricción](docs/diario_de_friccion.md) y [checkpoint acumulado](docs/U3_CHECKPOINT.md).
