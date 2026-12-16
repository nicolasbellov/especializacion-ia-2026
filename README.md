# Booking Core AI

**Asistente inteligente para consultas y políticas de una barbería ficticia**

Especialización en Inteligencia Artificial 2026 · Skillnest / Accenture / CChIA  
Autor: Nicolás Bello · Módulo 3 — Integración profesional

**Python · FastAPI · LangChain · RAG · Docker Compose · Gemini / ChromaDB (cadena real opt-in)**

[Instalación](#instalación-para-desarrollo) · [Arranque](#cómo-arrancar) · [Uso de la API](docs/api.md) · [Diseño funcional](docs/ficha_diseno_funcional.md) · [Evidencia U3.6](docs/cierre_u36_transferencia_automatizada.md)

---

## Panorama del proyecto

Booking Core AI explora cómo reducir la atención repetitiva y mejorar la consistencia de las respuestas sobre políticas de una barbería. El MVP académico integra una API, recuperación documental, una interfaz web y una agenda sintética. Responde con evidencia cuando la encuentra y se abstiene cuando no dispone de ella. No ejecuta reservas ni cancelaciones reales.

| Capacidades del laboratorio | Alcance |
| --- | --- |
| Consulta documental | Respuesta con fuente y traza; extracto reproducible en modo offline |
| Agenda | Disponibilidad ficticia de solo lectura |
| Seguridad | Validación de entradas, abstención, errores controlados y auditoría acotada |
| Integración | FastAPI, Swagger y una interfaz web; empaquetado con Docker Compose |

### Resultados de validación

| **686** | **92** | **8/8** | **6/7** |
| :---: | :---: | :---: | :---: |
| Tests aprobados | Subtests aprobados | Reglas README | Reglas DEC |

Certificación histórica del 11/12/2026: 3 omisiones deliberadas, 6/6 reglas RIE, 6/6 contrapruebas DEC, sin fallos ni errores. Versión evaluada: [232c8deb](https://github.com/nicolasbellov/especializacion-ia-2026/tree/232c8deb35d31899d32247dc7f0154acd6d7cbe2). Estas cifras corresponden a esa ejecución, no a una nueva corrida de este README.

**Portabilidad:** el 13/12/2026 se instaló el proyecto en otro equipo Windows con Python 3.12.10. Primera respuesta de salud HTTP 200 en 6 min 08 s desde la clonación (18 min 08 s desde el diagnóstico); reinicio comprobado en 7,3 s. Se conservaron 45 archivos de evidencia y se registraron 23 observaciones. [Informe de cierre](docs/cierre_u36_transferencia_automatizada.md).

**Evidencia actual en macOS (15/12/2026):** en un Mac Apple Silicon (macOS 27.3 arm64, Python 3.12.16, Docker 29.5 sobre Colima) la suite protegida dio 806 pruebas aprobadas, 92 subtests y las mismas 3 omisiones deliberadas, sin intentos de red externa de Python; prueba en frío 5/5, reglas README 8/8, stack Docker 7/7 y 15 de 15 escenarios por la interfaz. Una instalación limpia con Docker desde un clon nuevo alcanzó la primera respuesta de salud HTTP 200 en 60,8 s. La autoevaluación automática del Gate 3 dio 96,8 de 100; no es una aprobación académica. Versión evaluada: [11d3f5c](https://github.com/nicolasbellov/especializacion-ia-2026/tree/11d3f5c43ac7586bb9008a1a3bf9fb2e82a076c5). Fue una ejecución automatizada, no una transferencia a otra persona. Las cifras de Windows de esta portada son históricas y se conservan sin cambios; el detalle de ambas plataformas está en el [checkpoint](docs/U3_CHECKPOINT.md).

> **Estado académico:** transferencia automatizada acreditada como evidencia complementaria. La evaluación humana independiente no se realizó; DEC-7, CA-07 y CA-09 permanecen pendientes. CA-08, CA-10 y CA-11 solo se ejecutan en modo offline (U3.7) y su resultado consta en el [checkpoint](docs/U3_CHECKPOINT.md). El [informe del Gate 3](docs/gate3.md) es una autoevaluación automática, no una aprobación académica. No se afirma certificación productiva ni aprobación completa de U3.6.

## Arquitectura de la solución

~~~mermaid
flowchart TD
    U["Usuario"] --> W["Interfaz web · proxy"]
    U --> S["Swagger / cliente HTTP"]
    W --> A["FastAPI · contratos y auditoría"]
    S --> A
    A --> L["Lógica del servicio"]
    L --> M["Selección de cadena"]
    M --> Q{"Tipo de consulta"}
    Q -->|Agenda explícita| AG["Agenda sintética · solo lectura"]
    Q -->|Documental| R["Orquestación RAG"]
    R -->|Offline / respaldo autorizado| O["Recuperación léxica y extracto simulado"]
    O --> C["Corpus ficticio"]
    R -.->|Real opt-in| V["ChromaDB · recuperación"]
    V -.-> G["Gemini · generación"]
    O --> F["Validación de respuesta y citas"]
    G -.-> F
    AG --> Z["Respuesta JSON"]
    F --> Z
    classDef offline fill:#e6f4ea,stroke:#287a4b,color:#173b2a
    classDef optin fill:#fff3df,stroke:#a96b16,color:#5b370a,stroke-dasharray: 5 4
    class O,C,AG offline
    class V,G optin
~~~

El flujo verde representa componentes deterministas del laboratorio. Las líneas discontinuas muestran la cadena real opcional, cuya integración HTTP de extremo a extremo aún no está acreditada. La selección de cadena puede rechazar la consulta con HTTP 503 si el modo real no cumple sus prerrequisitos y no se autoriza respaldo. La auditoría correlaciona las respuestas válidas mediante su identificador de traza; no garantiza trazabilidad de todos los errores.

## Mapa de evidencias

| Documento | Qué encontrarás |
| --- | --- |
| [Ficha de diseño funcional](docs/ficha_diseno_funcional.md) | Problema, alcance, requerimientos y criterios de aceptación |
| [Referencia de la API](docs/api.md) | Contratos y ejemplos HTTP generados y comprobados |
| [Decisiones de arquitectura](docs/decisiones.md) | Alternativas y costos técnicos |
| [Matriz funcional](docs/matriz_pruebas.md) | Casos y cobertura |
| [Registro de ejecución](docs/registro_ejecucion.md) | Resultados históricos |
| [Matriz de riesgos](docs/matriz_riesgos.md) | Seguridad, mitigaciones y riesgos residuales |
| [Limitaciones conocidas](docs/limitaciones.md) | Inventario formal de límites |
| [Guion de la defensa](docs/defensa.md) | Problema, arquitectura, riesgos, demo y cierre en ocho minutos |
| [Respaldo de la demo](docs/demo_respaldo.md) | Respuestas reales del último ensayo, por si la demo falla en vivo |
| [Informe del Gate 3](docs/gate3.md) | Autoevaluación automática con la rúbrica del curso; no es la aprobación académica |
| [Insumos de la presentación](docs/presentacion_insumos.md) | Qué mostrar en cada diapositiva y de dónde sale cada dato |
| [Cierre y transferencia externa](docs/cierre_u36_transferencia_automatizada.md) | Instalación independiente automatizada, hallazgos y alcance pendiente |
| [Checkpoint académico](docs/U3_CHECKPOINT.md) | Evolución del Módulo 3 y trazabilidad |

---

## Manual de instalación y operación

Asistente académico para consultas sobre políticas de una barbería ficticia, con fuentes documentales y abstención cuando no hay evidencia.
Expone FastAPI (0.4.0) y una interfaz web; permite consultar una agenda sintética de solo lectura, sin reservar, cancelar ni consultar datos reales.
La demostración reproducible usa recuperación léxica y generación simulada, sin Gemini ni Chroma reales por HTTP; no es una solución productiva.

Operaciones de la API: GET /salud, POST /consulta (JSON con campo pregunta, texto de 1 a 2000 caracteres después de recortar espacios, sin campos extra).
La interfaz sirve GET / y GET /salud; POST /preguntar reenvía JSON a la API. Swagger y OpenAPI describen el contrato de la API.

## Requisitos

- Git; Docker con Compose para el stack de dos servicios. Comprueba con git --version y docker compose version.
- Python 3.11 (imagen) en ambos Dockerfile; Python 3.12.8 en el host Windows de referencia para pruebas e instalación sin Docker. Python 3.12 en el host es la versión recomendada. macOS en Apple Silicon con Python 3.12.16 y Docker sobre Colima quedó acreditado el 15/12/2026 por ejecución automatizada; Linux sigue siendo una adaptación aún no acreditada.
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

Para la defensa y el Gate 3 (U3.7), con los cambios guardados en Git, la solución apagada y los puertos 8000, 8001 y 8080 libres:

~~~bash
python medir_guion.py
python ensayo_demo.py
python ensayo_demo.py --comprobar
python verificar_gate3.py
python verificar_gate3.py --con-docker --escribir
python verificar_registros_trazas.py
python buscar_secretos.py --sin-imagen
~~~

- El medidor del guion aplica nueve reglas a [docs/defensa.md](docs/defensa.md): tiempos, identificadores, riesgos mayores, cifras, tecnologías, diapositivas, pasos de la demo, pendientes y secretos. La cifra de pruebas sale de la suite protegida.
- El ensayo de la demo arranca dos copias locales del servicio sin clave (8000 con la cadena simulada y 8001 con la cadena real, que debe responder 503), recorre siete pasos con los oráculos del proyecto y estima el tiempo. Con --respaldo escribe [docs/demo_respaldo.md](docs/demo_respaldo.md); con --comprobar falla si ese respaldo dejó de coincidir con el servicio.
- El verificador del Gate ejecuta las comprobaciones existentes y calcula el puntaje con la rúbrica del curso. Sin Docker el resultado es PROVISIONAL (exit 2). Con --con-docker levanta y apaga solo el proyecto booking-core-ai y responde APRUEBA (exit 0) o NO APRUEBA (exit 1); --escribir guarda [docs/gate3.md](docs/gate3.md). Es una autoevaluación automática: la aprobación académica la decide quien evalúa. La transferencia humana pendiente cuenta 0 de 1 y DEC-7 sigue restando.
- El verificador de registros y trazas necesita Docker: envía por la interfaz las diez consultas positivas etiquetadas y comprueba CA-08 y CA-10 en modo offline, con una credencial sintética generada al ejecutar que nunca se guarda ni se imprime. Solo informa conteos y no acredita CA-07 ni CA-09.
- El escáner de secretos con --sin-imagen revisa los archivos versionados sin Docker y lo declara; sin esa opción exige además el nombre de una imagen construida.

Evidencia histórica fechada: [registro de ejecución](docs/registro_ejecucion.md), [matriz funcional](docs/matriz_pruebas.md), [matriz de riesgos](docs/matriz_riesgos.md). Las cifras de esas corridas no son una promesa de resultados futuros.

## Cómo detener

Para Uvicorn iniciado manualmente, Ctrl+C en su terminal y comprueba que ya no escucha. Para Docker, desde raíz:

~~~bash
docker compose --env-file practicas/u3_4/b40_offline.env -f compose.yaml -f compose.b40-offline.yaml down
docker compose --env-file practicas/u3_4/b40_offline.env -f compose.yaml -f compose.b40-offline.yaml ps -a
~~~

Esperado: contenedores y red propios eliminados; ningún servicio restante en ps -a. Se conservan imágenes. No uses prune global ni borres índices o datos ajenos.

## Decisiones técnicas

Detalle y fundamentos en [decisiones de arquitectura](docs/decisiones.md).

- **D-01:** recuperación offline reproducible y cadena real opt-in.
- **D-02:** respaldo explícito de cadena completa y 503 visible.
- **D-03:** agenda sintética separada, sin operaciones reales.
- **D-04:** contratos validados, estados funcionales y errores seguros.
- **D-05:** defensa en capas y auditoría acotada.
- **D-06:** API e interfaz en dos contenedores.
- **D-07:** documentación API generada y comprobada.
- **D-08:** evidencia versionada y regresión protegida.

## Limitaciones conocidas

Detalle, origen, riesgo, efecto y decisión en [limitaciones conocidas](docs/limitaciones.md).

- **LIM-01:** ambigüedad léxica de la réplica aislada B42, no defecto acreditado del Capstone.
- **LIM-03:** variante con guiones evade el filtro ensayado.
- **LIM-04:** afirmación agregada no detectada por control mecánico.
- **LIM-05:** cantidad en letras no detectada por control mecánico.

Prototipo académico sin reservas reales ni validación HTTP real de Gemini/Chroma. CA-07 y CA-09 pendientes; CA-08, CA-10 y CA-11 solo tienen evidencia en modo offline, registrada en el [checkpoint](docs/U3_CHECKPOINT.md); la prueba en frío Python no sustituye CA-11. La supervisión es propuesta y ningún riesgo productivo se acepta. El escaneo de secretos y la guardia Python son acotados. Transferencia automatizada externa realizada; evaluación humana independiente pendiente. La recuperación offline de políticas de cancelación y la claridad del mensaje de abstención son mejoras pendientes registradas en el [cierre de U3.6](docs/cierre_u36_transferencia_automatizada.md). Ver [ficha funcional](docs/ficha_diseno_funcional.md), [matriz de riesgos](docs/matriz_riesgos.md), [registro de alucinaciones](docs/registro_alucinaciones.md) y [matriz modelo](docs/matriz_modelo.md).

Ejecuta python verificar_decisiones.py desde raíz: las seis reglas documentales deben aprobar; DEC-7 permanece bloqueada hasta completar B45/L2. El código de salida global sigue siendo 1 mientras falte esa evidencia; no equivale a una aprobación completa.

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
- `medir_guion.py`, `ensayo_demo.py`, `rubrica_gate3.py`, `verificar_gate3.py`, `verificar_registros_trazas.py`: guion, ensayo de la demo, rúbrica y verificadores del Gate 3 (U3.7).
- `docs/defensa.md`, `docs/demo_respaldo.md`, `docs/gate3.md`, `docs/presentacion_insumos.md`: guion de la defensa, respaldo de la demo, informe del Gate e insumos de la presentación.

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
