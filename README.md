# Especialización IA 2026 — Booking Core AI

## Módulo 3 · U3.3 — Compón tus servicios y documenta el procedimiento [Core]

Procedimiento académico vigente para Booking Core AI, API 0.3.0 e interfaz 0.1. Datos ficticios, modo offline; no consulta ni modifica reservas reales. No acredita la integración real de Gemini, agenda simulada ni Gate 3. Registro técnico: [checkpoint](docs/U3_CHECKPOINT.md). Autorrevisión diferida registrada el 07/12/2026; ENT 7/7 en el commit de entrega 8235cc4af033053268355918c87e492a34e18c3f. No fue revisión independiente. Entrega registrada en Skillnest; calificación pendiente.

## Requisitos

Git, Docker Desktop/Engine con Docker Compose (comando sin guion), acceso a imágenes y dependencias para construir, Python 3.12 para verificadores locales, Windows PowerShell como entorno de referencia. Puertos 8000, 8080 y 8099 libres. No detener servicios ajenos. No ejecutar dos clones simultáneamente con el mismo nombre de proyecto y puertos.

En una carpeta nueva, ejecutar:

~~~powershell
git clone --branch feature/modulo-3-booking-core-ai https://github.com/nicolasbellov/especializacion-ia-2026.git booking-core-ai-revision
Set-Location booking-core-ai-revision
docker compose version
git status --short
Get-NetTCPConnection -LocalPort 8000,8080,8099 -State Listen -ErrorAction SilentlyContinue
docker ps -a
py -3.12 -m venv .local/venv-capstone
$py = '.\.local\venv-capstone\Scripts\python.exe'
& $py -m pip install -r requirements-dev.txt
& $py -m pip check
~~~

Esperar clon limpio, ningún listener en esos puertos, ningún contenedor del proyecto previo y pip check sin dependencias rotas. Si un requisito falla, detener el procedimiento y registrar el hallazgo. El entorno virtual se crea localmente, no se versiona. En Linux/macOS, usar python3.12 -m venv .local/venv-capstone, ejecutar .local/venv-capstone/bin/python en lugar de & $py, lsof para puertos y curl en vez de curl.exe.

## Configuración

La plantilla [.env.example](.env.example) se versiona; el archivo local .env se ignora por Git y por los contextos de construcción. La composición de este Core es deliberadamente offline y usa la plantilla vacía con --env-file .env.example; no hace falta copiar secretos ni índices. Si se necesita crear un .env local para otra actividad, copiar la plantilla solo si no existe; no sobrescribirlo.

| Variable | Tipo y origen |
|---|---|
| GEMINI_API_KEY | Secreto opcional; dejar vacío en este laboratorio. Solo para otro ensayo real autorizado, obtener una clave propia del proveedor. No publicarla. |
| ENTORNO | Configuración; desarrollo por defecto, o produccion. |
| GEMINI_MODEL | Identificador de modelo documentado en la plantilla; no se utiliza en Compose offline. |
| BOOKING_CORE_MODO | Offline por defecto; Compose lo fuerza y no permite consumo real en esta actividad. |
| API_URL | Dirección interna de la interfaz, definida en compose.yaml; http://api:8000. |
| BOOKING_CORE_API_URL | Override opcional de laboratorio, solo para control negativo; no definir normalmente. |

La terminal tiene precedencia sobre el archivo de entorno. Antes de arrancar, verificar que no arrastra variables de laboratorio (se comprueba presencia, nunca se imprime el valor):

~~~powershell
if ((Test-Path Env:GEMINI_API_KEY) -or (Test-Path Env:ENTORNO) -or (Test-Path Env:BOOKING_CORE_API_URL) -or (Get-ChildItem Env: | Where-Object Name -like 'COMPOSE_*')) {
    throw 'Usa una terminal de laboratorio sin variables de configuracion heredadas.'
}
git check-ignore -v .env
git ls-files -- .env
~~~

El último comando no debe imprimir ningún archivo. No ejecutar docker compose config sin --quiet o --services con credenciales reales.

## Cómo arrancar

~~~powershell
docker compose --env-file .env.example config --quiet
docker compose --env-file .env.example up -d --build --wait
~~~

El primer comando no imprime nada si es válido; el segundo construye y levanta ambos servicios con un solo comando. API: http://127.0.0.1:8000/docs y http://127.0.0.1:8000/salud. Interfaz: http://127.0.0.1:8080 y http://127.0.0.1:8080/salud. Puerto interno de ambos: 8000. Las publicaciones se limitan a loopback. La API debe estar healthy antes de arrancar la interfaz.

## Cómo comprobar que funciona

~~~powershell
docker compose --env-file .env.example ps
curl.exe -sS http://127.0.0.1:8000/salud
curl.exe -sS http://127.0.0.1:8080/salud
& $py cliente_externo.py http://127.0.0.1:8000
~~~

Dos servicios healthy; API estado ok, entorno desarrollo y modelo sin clave; interfaz estado ok y api http://api:8000; cliente 15/15. Abrir http://127.0.0.1:8080, escribir «¿Qué verificaciones y confirmación se requieren para modificar una cita?» y pulsar Preguntar: HTTP 200, RESPONDIDA, fuente 03_reprogramacion.md. Pregunta vacía: HTTP 422, entrada_invalida. Pregunta de precio real: HTTP 200 SIN_EVIDENCIA. Las consultas viajan por POST con JSON.

Antes de ejecutar verificadores que crean contenedores, apagar el proyecto con el comando de Cómo detener. Luego, desde raíz:

~~~powershell
& $py verificar_dockerfile.py
& $py verificar_dockerfile.py interfaz/Dockerfile
& $py buscar_secretos.py booking-core-ai:0.3
& $py buscar_secretos.py booking-core-ai-interfaz:0.1
& $py verificar_stack.py
& $py verificar_imagen.py booking-core-ai:0.3
& $py verificar_entrega.py
~~~

Esperados: DF 7/7 en cada Dockerfile, SEC 5/5 en cada imagen, STK 7/7, IMG API 6/6. ENT 7/7 solo después de registrar la revisión válida; mientras esté pendiente, ENT-6 debe fallar. Los scripts STK e IMG apagan sus propios contenedores. El escáner SEC es heurístico, no una auditoría integral. Control negativo opcional: verificar_stack.py --localhost-negativo, esperado 6/7 y exit 1 en STK-5.

Archivos de ejecución y evidencia: [compose.yaml](compose.yaml), [Dockerfile](Dockerfile), [interfaz/Dockerfile](interfaz/Dockerfile), [interfaz/requirements.txt](interfaz/requirements.txt), [requirements-dev.txt](requirements-dev.txt), [verificar_dockerfile.py](verificar_dockerfile.py), [verificar_imagen.py](verificar_imagen.py), [buscar_secretos.py](buscar_secretos.py), [verificar_stack.py](verificar_stack.py), [verificar_entrega.py](verificar_entrega.py), [registro de revisión](docs/verificacion_cruzada.md). 

## Cómo detener

~~~powershell
docker compose --env-file .env.example down
docker compose --env-file .env.example ps -a
~~~

Se eliminan los dos contenedores y la red del proyecto; ps -a no debe listar servicios. Se conservan las imágenes. Para la revisión diferida prevista por la consigna, y únicamente cuando corresponda, eliminar las imágenes propias de esta composición con docker compose --env-file .env.example down --rmi all; no usar prune global ni borrar datos ajenos.

## Problemas frecuentes

- Docker no se reconoce en VS Code: cerrar completamente VS Code y reabrir, o refrescar PATH de máquina y usuario con PowerShell: `$env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")`.
- Puerto ocupado: identificar el proceso con Get-NetTCPConnection o docker ps; detener solo un servicio propio autorizado. Si se cambia un puerto, actualizar compose.yaml, README y verificar_stack.py.
- 404 al consultar desde interfaz: confirmar que API_URL apunta a http://api:8000, no localhost; quitar el override de laboratorio y recrear con el comando de arranque.
- 502: la API está detenida o no alcanzable; consultar docker compose --env-file .env.example ps -a y logs --tail 30 api, sin compartir datos sensibles. Recuperar con el comando de arranque.
- Salud sin clave: esperado en offline. No añadir una credencial real para resolverlo.
- requirements.txt not found al construir interfaz: comprobar que el archivo dedicado está versionado y que build apunta a ./interfaz.
- STK-1 con proyecto preexistente: apagar únicamente el proyecto propio antes de ejecutar el verificador. ENT-6 pendiente: completar la revisión auténtica, no editar estados para hacer pasar el script.

## Verificación cruzada

El revisor trabaja en clon nuevo y sigue exclusivamente este README; registra los seis resultados y sus hallazgos en [docs/verificacion_cruzada.md](docs/verificacion_cruzada.md). El autor observa sin resolver problemas durante la prueba, decide después y registra motivo. Se admite revisión asincrónica o una persona con Docker que desconozca el proyecto. Si no se encuentra a nadie, la consigna admite autorrevisión diferida al menos un día, terminal nueva, imágenes propias eliminadas y clon nuevo, avisando al evaluador de que no es revisión independiente. No compartir credenciales ni salidas de configuración resuelta. No marcar PASA sin evidencia. El verificador ENT comprueba formato y consistencia; no puede autenticar al revisor.

### Auditoría rápida (mejora posterior a la entrega U3.3)

Con las dependencias instaladas en el entorno virtual, ejecutar `& $py main.py` desde la raíz. Reutiliza el ensayo Gate 2 con modelos simulados y un índice local separado, sin Gemini real ni reservas reales. `& $py main.py --help` muestra la ayuda. Para la API y la interfaz de U3.3 se mantiene el procedimiento Compose anterior; este lanzador no reemplaza ENT ni las pruebas end-to-end. [Matriz de riesgos consolidada](docs/matriz_riesgos.md). Pruebas del lanzador y matriz: `& $py -m unittest discover -s tests -p test_main_auditoria.py -v`.

---

## Módulo 3 · U3.1 · Bloque 34 — Actividad Core

**Define tus criterios de aceptación y tu plan por hitos.** Skillnest · Accenture · CChIA.

Entrega de diseño funcional del Capstone académico, preparada el 02/12/2026. Booking Core AI busca responder consultas recurrentes de una barbería ficticia mediante RAG y exponer la solución mediante FastAPI, con agenda simulada de solo lectura y empaquetado Docker. La construcción e integración del servicio HTTP corresponden a las unidades siguientes. No se accede a Booking Core productivo.

### Documentos para evaluación

| Entregable | Archivo |
|---|---|
| Ficha de Diseño Funcional: problema, requerimientos, alcance, arquitectura, aceptación y plan | [Ficha completa](docs/ficha_diseno_funcional.md) |
| Arquitectura objetivo | [Diagrama PNG](docs/diagrama_arquitectura.png) |
| Revisión humana externa del 02/12/2026 y decisiones del autor | [Registro de revisión](docs/revision_alcance.md) |
| Explicación accesible de los doce criterios | [Guía de comprobación](docs/guia_comprobacion_criterios.md) |
| Presupuesto y selección de alcance | [Script de presupuesto](presupuesto/presupuesto_booking_core.py) |
| Verificadores y resumen | [Verificador base](verificar_ficha.py) · [Datos de ficha](ficha_datos.py) · [Resumen](resumen_ficha.py) · [Verificador completo](verificar_ficha_completa.py) |
| Evidencias y seguimiento | [Checkpoint M3](docs/U3_CHECKPOINT.md) |
| Segunda opinión IA (complementaria, no sustituto de revisión humana) | [Revisión Gemini](docs/U3_1_CORE_REVISION_GEMINI.md) |

### Estado de la entrega

- 7 RF, 5 RNF; 4 RF imprescindibles, 1 deseable y 2 fuera de alcance.
- 12 criterios, 9 requerimientos obligatorios cubiertos, 5 hitos; sin criterios ni hitos huérfanos.
- 24 horas confirmadas por el autor: 11 h de construcción, 7,2 h de pruebas/documentación/defensa, 1 h de holgura y 4,8 h de margen de imprevistos. Total planificado 18,2 h.
- Revisión humana auténtica: dos hallazgos, dos decisiones aplicadas y un acierto concreto. La prueba ciega inicial fue parcial; la valoración posterior comunicada por el autor es favorable, sin acreditación individual de los doce CA. Identidad de la revisora reservada en el repositorio público.
- Evidencia Windows del 02/12/2026, commit [5267c08](https://github.com/nicolasbellov/especializacion-ia-2026/commit/5267c08c526d7e91f5472920776259252be33640): verificador completo exit 0 sin errores ni avisos; regresión B34 8/8 PASS (7,171 s). Acumulado específico M3: 28/28 pruebas distintas en los cortes documentados, no una corrida global. Se verifica el diseño documental, no la ejecución de los criterios de aceptación del servicio.
- Entrega en Skillnest pendiente de confirmación; no se afirma aprobación institucional.

### Reproducir la comprobación documental

Desde la raíz del repositorio, en la versión de esta entrega, con Python 3.12 disponible. No requiere instalar dependencias externas, acceder a Gemini, disponer del índice vectorial ni utilizar credenciales.

~~~powershell
py -3.12 presupuesto/presupuesto_booking_core.py --horas 24
py -3.12 resumen_ficha.py
py -3.12 verificar_ficha_completa.py
$LASTEXITCODE
py -3.12 -m unittest discover -s tests -p "test_ficha_completa_b34.py" -v
$LASTEXITCODE
~~~

Resultado esperado: «Ficha verificada: las cinco secciones son coherentes», código 0; ocho pruebas de regresión exitosas. El resultado del verificador no certifica la prueba ciega ni implica que FastAPI o Docker estén implementados.

---

## Historial académico — Módulo 2 (Gate 2)

A continuación se conserva la documentación histórica de Gate 2 y Gate 1. Las instrucciones de ejecución de Gate 2 pertenecen a esa etapa, no a la actividad Core de U3.1.

### Especialización IA 2026 — Booking Core AI | Gate 2

**Entrega académica U2.8, Módulo 2.** Véase [portada de Gate 2 y rúbrica](docs/U2_8_GATE2_CORE_ENTREGA.md). El sistema integra un servicio RAG de políticas de barbería ficticias; no accede a Booking Core real. Estado: instalación limpia y cuatro criterios validados en Windows, corrida Gemini real y supervisión PASS; abstención ante precios y disponibilidad reales PASS; evidencia completa en la portada. Gate 2 entregado en Skillnest el 26/11/2026; calificación oficial 6,9/7,0 (04/12/2026).

## Reproducir el servicio de Gate 2 (Windows PowerShell)

~~~powershell
git clone --branch feature/u2-8-gate2-rag-booking-core-ai https://github.com/nicolasbellov/especializacion-ia-2026.git
cd especializacion-ia-2026
py -3.12 -m venv .venv-gate2
$py = '.\.venv-gate2\Scripts\python.exe'
& $py -m pip install -r requirements.txt
& $py -m pip check
& $py verificar_entorno.py --modo simulado --permitir-indice-nuevo
& $py -m pytest test_gate2.py -v
& $py -m unittest discover -s tests -p 'test_gate2_incremental.py' -v
& $py ensayo_gate2.py
& $py servicio_rag.py --modo simulado
& $py servicio_rag.py --modo simulado
~~~

Python 3.12 es la versión de referencia; en Linux/macOS crear venv con python3 y usar .venv-gate2/bin/python. La primera corrida simulada crea un índice Chroma separado en .local/gate2_simulado; siguientes corridas lo reutilizan. Los embeddings y el LLM de ese modo son sintéticos. No requiere Gemini ni llamadas de red para las pruebas (instalar paquetes sí requiere acceso a paquetes).

### Real Gemini (opt-in)

Crear .env a partir de .env.example y definir GEMINI_API_KEY y GEMINI_MODEL localmente, sin publicar la clave. El script utiliza la misma colección académica B24 y modelo de embeddings. La primera corrida en un clon limpio indexa cinco documentos, consume cuota; siguientes corridas reutilizan el índice. No copia ni sube vectorstore/.

~~~powershell
git check-ignore .env
& $py verificar_entorno.py --modo real --permitir-indice-nuevo
& $py servicio_rag.py --modo real --supervision interactiva --pregunta '¿Qué requisitos ficticios se deben cumplir para reprogramar una cita?'
$LASTEXITCODE
~~~

El flujo imprime auditoría JSON de aplicación y después respuesta, fuentes, consumo y latencia. La consola solicita s/n para una cancelación **solo ficticia**. Las decisiones automatizadas de demo no son una aprobación humana. No introduzca información real de clientes. Un resultado retenido por falta de citas o contexto devuelve 2; un error controlado devuelve 1. Una ejecución normal con respuesta citada devuelve 0.

### Cambios del corpus

El servicio no reindexa en cada consulta. Ante cambios, usar --actualizar de forma explícita. El test incremental crea y modifica su propio índice temporal sin tocar el índice original. Si se actualiza vectorstore/ real, primero respaldarlo con procesos cerrados. Una actualización parcial deja bloqueo y requiere restauración de respaldo.

### Evidencia y gobernanza

- [Autochequeo 4 criterios](test_gate2.py), [ensayo funcional](ensayo_gate2.py), [actualización incremental](tests/test_gate2_incremental.py).
- [Métricas reales B27](resultados_evaluacion.txt), [mediciones reales B28](registros_latencia_costo.jsonl), [decisión de personalización](decision_personalizacion.md).
- [Matriz de riesgos Gate 2](data/matriz_riesgos_gate2.json), [registro prompt activo](prompts/booking_core_ai/registro_gate2.json), [supervisión](gate2/supervision.py), [autoevaluación](rubrica_gate2.py).
- No registrar PII ni textos crudos en logs de aplicación; no publicar .env ni bases vectoriales. Los costos se estiman con tarifas ficticias B28 y se etiquetan, no son facturación.

---

## Historial del Módulo 1 — Gate 1

## Miniaplicación Gate 1 — Módulo 1

Proyecto académico desarrollado para la Especialización en Desarrollo con IA Generativa de Skillnest, Accenture y CChIA.

### 1. Objetivo

Implementar una miniaplicación Python que consuma un modelo de inteligencia artificial generativa mediante una API REST.

La aplicación permite:

- Construir solicitudes HTTP para Gemini.
- Autenticarse mediante una API key almacenada fuera del repositorio.
- Enviar preguntas y recibir respuestas del modelo.
- Incorporar instrucciones de sistema y esquemas JSON.
- Extraer y validar respuestas estructuradas.
- Gestionar errores HTTP, conexión, tiempo de espera y JSON.
- Ejecutar pruebas automatizadas.

### 2. Tecnologías

- Python 3.12.8 (versión utilizada durante el desarrollo).
- Google Gemini API.
- requests.
- python-dotenv.
- Git y GitHub.
- unittest.

Modelo utilizado y validado:
`gemini-3.5-flash-lite`

El modelo puede cambiarse mediante la variable `GEMINI_MODEL`.

### 3. Estructura del proyecto

- `src/consumir_gemini.py`: cliente REST principal.
- `src/comparar_modelos_u14.py`: comparación de modelos.
- `src/reanudar_comparacion_u14.py`: recuperación de mediciones.
- `prompts/`: banco de prompts y validaciones U1.5.
- `tests/`: pruebas automatizadas y ejercicios.
- `docs/`: arquitectura, evidencias y mediciones.
- `requirements.txt`: dependencias fijadas.
- `.env.example`: ejemplo de configuración.
- `.gitignore`: exclusiones de seguridad.
- `modulos/`: organización del programa académico.

### 4. Instalación

Clonar el repositorio:

```powershell
git clone https://github.com/nicolasbellov/especializacion-ia-2026.git
cd especializacion-ia-2026
```

Crear el entorno virtual:

```powershell
py -3.12 -m venv venv
```

Si no está disponible el lanzador de Python 3.12, utilizar una instalación compatible de Python 3.10 o superior.

Instalar dependencias:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

Comprobar su consistencia:

```powershell
.\venv\Scripts\python.exe -m pip check
```

No es obligatorio activar el entorno virtual en PowerShell. Los comandos utilizan directamente su intérprete Python.

### 5. Configuración

Crear el archivo local:

```powershell
Copy-Item .env.example .env
```

Editar `.env` local y completar la variable con una credencial real solo para uso autorizado. El ejemplo se deja sin valor:

```dotenv
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.5-flash-lite
```

La credencial debe obtenerse mediante el proveedor de la API.

**Seguridad:** nunca subir `.env` ni compartir claves reales. El archivo se encuentra excluido mediante `.gitignore`.

### 6. Ejecución principal

Desde la raíz del proyecto:

```powershell
.\venv\Scripts\python.exe -m src.consumir_gemini
```

Si la conexión funciona, la aplicación muestra un texto generado por Gemini.

Ejemplo de una ejecución validada durante el desarrollo:

```text
Resultado: ¡Conexión establecida y funcionando perfectamente!
```

Para comprobar el código de salida en PowerShell:

```powershell
$LASTEXITCODE
```

El valor esperado es `0` cuando finaliza correctamente.

Ante errores controlados, el programa muestra un mensaje y termina con código `1`.

### 7. Pruebas automatizadas

Ejecutar:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v
```

Resultado verificado en el entorno de desarrollo:

```text
Ran 19 tests

OK
```

Las pruebas cubren extracción de respuestas, errores de conexión, autenticación simulada, timeouts, estructura de peticiones y validación JSON.

Estas pruebas utilizan simulaciones para verificar el cliente sin necesitar llamadas reales al proveedor.

### 8. Respuestas JSON estructuradas

El cliente permite configurar instrucciones de sistema y un esquema de respuesta mediante:

```python
armar_peticion(
    pregunta,
    system_instruction,
    response_schema
)
```

Posteriormente, la salida puede procesarse con:

```python
parsear_respuesta_json(texto, response_schema)
```

Ejemplo de respuesta validada durante U1.5:

```json
{
  "intencion": "crear",
  "confianza": 0.99
}
```

La validación básica verifica claves obligatorias, tipos de datos y restricciones definidas en el esquema.

### 9. Manejo de errores

La aplicación contempla:

- Preguntas vacías o inválidas.
- Errores de autenticación HTTP 401/403.
- Solicitudes rechazadas HTTP 400.
- Límites de cuota HTTP 429.
- Respuestas HTTP no exitosas, incluido 503.
- Fallos de conexión y timeout.
- Respuestas sin JSON válido.
- Estructuras de respuesta inesperadas.

Los errores se comunican mediante excepciones y mensajes controlados.

### 10. Comparación de modelos — U1.4

Los scripts de U1.4 permiten registrar latencia, consumo de tokens, respuestas y costos estimados.

Las mediciones se almacenan en:

`docs/mediciones_modelos_u14.csv`

Las tarifas utilizadas son referencias del ejercicio y deben comprobarse nuevamente antes de utilizarlas para estimaciones actuales.

Estos scripts son complementarios y no forman parte de la ejecución principal del Gate 1.

**Nota:** ejecutarlos genera nuevas solicitudes reales a la API y podría consumir cuota o generar cargos.

### 11. Documentación de arquitectura

El directorio `docs/` contiene las decisiones de arquitectura, los diagramas y las evidencias técnicas generadas durante el Módulo 1.

La documentación se conserva para evolucionar la aplicación durante los módulos siguientes.

### 12. Estado del proyecto

- Cliente REST implementado.
- Manejo básico de errores implementado.
- Pruebas automatizadas: 19/19 aprobadas.
- Conexión real con Gemini verificada.
- Respuesta JSON estructurada verificada.
- Ensayo de instalación limpia: completado satisfactoriamente desde GitHub, con 19/19 pruebas aprobadas. Evidencia en docs/registro_ensayo_gate1.md.
- Gate 1: pendiente de evaluación formal.

## Evolución del programa

- Módulo 1: fundamentos técnicos y consumo de API.
- Módulo 2: orquestación, agentes y RAG.
- Módulo 3: integración, despliegue y validación end-to-end.

El repositorio constituye una base incremental para los siguientes módulos de la especialización.

## Evidencia del Gate 1

Se realizó un ensayo de instalación limpia
clonando el repositorio directamente desde GitHub.

Resultados:
- 19/19 pruebas automatizadas aprobadas.
- Instalación de dependencias sin conflictos.
- Consumo exitoso de la API Gemini.
- Código de salida 0.
- Exclusión de credenciales locales verificada.

Consultar el [registro completo del ensayo](docs/registro_ensayo_gate1.md).

## Proyecto integrador en evolución: Booking Core AI (agenda de barbería)

**Objetivo final:** conectar un agente conversacional con la agenda real de **Booking Core**, con **AES Barber** como piloto, para consultar servicios y disponibilidad, y preparar solicitudes de reservas, cambios o cancelaciones mediante el backend autorizado.

- **Repositorio académico (este):** Gemini, prompts, herramientas, memoria, supervisión, trazas y RAG.
- **Aplicación de agenda (repositorio separado `nicolasbellov/booking-core`):** fuente transaccional de servicios, profesionales, clientes y citas.
- **U2.4:** herramientas y reservas **simuladas**, sin conexión a la agenda real.
- **U2.5/Bloque 24/L1:** [primer laboratorio RAG para documentación ficticia](docs/u2_5_b24_rag_booking_core.md), con embeddings Gemini y Chroma local. No conecta ni modifica Booking Core.
- **U2.5/Bloque 24/L2:** [comparación de chunking fijo y recursivo](docs/u2_5_b24_chunking_comparativo.md), validada en Windows.
- **U2.5/Bloque 24/L3 (actividad práctica completada técnicamente):** [indexación de cinco documentos propios y persistencia Chroma](docs/u2_5_b24_l3_indexacion_booking_core.md), scripts `indexar_corpus.py` y `verificar_vectorstore_b24.py`. En Windows se generaron **10 chunks con Gemini real**, se verificaron desde un proceso independiente y la segunda ejecución evitó volver a calcular embeddings. La suite L3 cerró con **9/9 pruebas Windows**, y el índice `vectorstore/` sigue excluido de Git. **Bloque 24: 3/3; U2.5: 3/15 lecciones completadas técnicamente**. Siguiente: B25/L1.
- **U2.5/Bloque 25/L1 (completada técnicamente):** [receta reutilizable de indexación y persistencia](docs/u2_5_b25_receta_indexacion.md) en `src/receta_indexacion_b25.py`, reproducida con **3 textos del curso → 3 chunks reales Gemini** en `.local/chroma_b25_receta/`. **7/7 pruebas Windows aprobadas**, recarga de 3 chunks desde otro proceso y reejecución sin re-embedding. El índice se mantiene aislado de `vectorstore/` y `.local/chroma_b24/`. **U2.5: 4/15 lecciones completadas técnicamente**; siguiente B25/L2 (troubleshooting).
- **U2.5/Bloque 25/L2 (guía estudiada):** [troubleshooting oficial de vector stores y extensión segura](docs/u2_5_b25_troubleshooting_vectorstores.md). Diagnóstico read-only en `src/diagnosticar_chroma_b25.py` y pruebas de errores 429, consistencia y permisos en `tests/test_troubleshooting_b25.py`. No requiere nueva indexación Gemini ni altera los índices existentes. **U2.5: 5/15 lecciones; Bloque 25: 2/3**, con siguiente actividad B25/L3 pendiente de su consigna.
- **U2.5/Bloque 25/L3 (completada técnicamente en Windows):** [script de tienda ficticia](replica_ejemplo.py) y [guía B25/L3](docs/u2_5_b25_l3_replica_corpus_ejemplo.md). Corpus oficial de **5 textos/490 caracteres**, chunking **150/20**, **8/8 pruebas Windows OK**, **5 chunks indexados con Gemini real** en `.local/chroma_b25_tienda_ejemplo/`; recarga independiente y repetición **sin re-embedding**. El curso no exige commit/entrega; se versionó solo el código a petición del estudiante. **B25 3/3; U2.5 6/15**, siguiente Bloque 26 (búsqueda semántica).
- **U2.5/Bloque 26/L1 (completada técnicamente en Windows):** [recuperación semántica, distancias y Retriever](docs/u2_5_b26_l1_recuperacion_semantica.md), código `src/recuperacion_semantica_b26.py` y `tests/test_recuperacion_semantica_b26.py`. Demo offline con `DeterministicFakeEmbedding(size=16)` reprodujo el ranking del curso; **9/9 tests Windows OK**. Búsqueda real Gemini (solo embedding de pregunta) en el índice B25/L1 existente → **TimeoutError 1.º (distancia 0.5494)**, mocks 2.º (0.7277), costos 3.º (0.7557). Sin reindexar ni alterar corpus persistidos. **U2.5: 7/15; siguiente B26/L2 (citas de fuentes).**
- **U2.5/Bloque 26/L2 (lección «Ver» completada; sin Gemini):** [citas y fuentes](docs/u2_5_b26_l2_citas_fuentes.md) con `citas_demo.py` y `tests/test_citas_demo_b26.py`. Dos documentos oficiales con metadata → **4 chunks** (splitter **90/10**) y mapa **[1]/[2] manual_cliente.md; [3]/[4] manual_costos.md**. Prompt restringido al contexto y manejo de cita inexistente **[99]**. **11/11 tests CI y 11/11 tests Windows PASS** (`1.651s`); ejecución local del mapa y prompt verificada, sin API. **U2.5 8/15; Bloque 26 2/3**. Siguiente B26/L3, recuperación y prompt dinámico sobre corpus propio.
- **U2.5/Bloque 26/L3 (validada técnicamente con Gemini real en Windows):** [recuperación + prompt dinámico con citas](docs/u2_5_b26_l3_recuperacion_prompt.md), [código](recuperacion.py) y [14 tests](tests/test_recuperacion_b26_l3.py). Reutiliza **SIN BORRAR NI REINDEXAR** `vectorstore/` de B24/L3 (**5 documentos, 10 chunks Gemini, metadata e IDs propios**). **12/12 tests Windows**, dos preguntas con **contextos diferentes** (`True`), respuesta Gemini **se abstuvo** de inventar el precio real de AES Barber y respuesta de reprogramación con cita `[1]` **contrastada** en `03_reprogramacion.md`. El bug de citas agrupadas `[1, 3]` se corrigió en `citas_demo.py` y se verificó en [CI #43557790465](https://github.com/nicolasbellov/especializacion-ia-2026/actions/runs/43557790465) (**13/13 B26/L2 y 14/14 B26/L3**). **B26 3/3, U2.5 9/15**; entrega institucional en Skillnest pendiente de confirmación.
- **U2.5/Bloque 27/L1 («Ver» completada; precisión, recall y F1):** [ejemplo oficial de métricas](metricas_recuperacion.py), [15 pruebas offline](tests/test_metricas_recuperacion_b27.py) y [apunte](docs/u2_5_b27_l1_metricas_recuperacion.md). Sobre cinco documentos **ficticios del curso**, `doc0` es el único relevante: **precision@3 = 0.3333, recall@3 = 1.0 y F1@3 = 0.500**, máximo del ranking fijo en k=3. [CI #44136512566](https://github.com/nicolasbellov/especializacion-ia-2026/actions/runs/44136512566) PASS **y 15/15 tests Windows OK** (`0.121s`); script reprodujo la tabla oficial, Git quedó limpio, sin Chroma ni API. **NO son métricas medidas del retriever de Booking Core**, cuyo conjunto etiquetado sigue pendiente. **B27 1/3; U2.5 10/15**. Siguiente B27/L2: evaluación con preguntas etiquetadas.
- **U2.5/Bloque 27/L2 («Ver» completada: evaluación de varias preguntas):** [script oficial](evaluacion_rag.py), [18 tests offline](tests/test_evaluacion_rag_b27.py) y [guía](docs/u2_5_b27_l2_evaluacion_conjunto.md). Dataset didáctico de **4 preguntas**, con etiquetas `doc0..doc3` y recuperaciones **simuladas** del curso: **precisión promedio=0.25, recall promedio=0.75**; clave API inválida falla con P=R=0. Casos borde: P=0.0 sin recuperados y R=`None` sin relevantes (promedio ignora `None`). **[CI #44407807479](https://github.com/nicolasbellov/especializacion-ia-2026/actions/runs/44407807479) PASS y 18/18 tests Windows OK** (`0.168s`); script local reprodujo resultados oficiales, Git limpio al término, sin Gemini ni indexación. Estos resultados **NO miden** el retriever real de Booking Core. **B27 2/3; U2.5 11/15**, siguiente B27/L3 sobre conjunto etiquetado del índice propio.
- **U2.5/Bloque 27/L3 (actividad real preparada, métricas Gemini pendientes):** [evaluacion_recuperacion.py](evaluacion_recuperacion.py), [12 preguntas etiquetadas ANTES del retrieval](data/etiquetas_b27_l3_booking_core.json), [18 tests offline](tests/test_evaluacion_recuperacion_b27_l3.py) y [guía de entrega](docs/u2_5_b27_l3_evaluacion_real.md). Cinco fuentes ficticias, **10 chunks con IDs SHA-256 originales** y chunking **550/80**; diez preguntas con fragmentos relevantes y dos sin respuesta factual. El evaluador verifica inventario/huella sin API, compara k=3 y k=5 con **dos corridas reales por configuración** (Gemini solo embeddings de pregunta) y guarda registros sin sobrescribir. **18/18 tests CI PASS** en [#44411526152](https://github.com/nicolasbellov/especializacion-ia-2026/actions/runs/44411526152), **NO** son resultados de recuperación real. Pendiente Windows, `resultados_evaluacion.txt` real y entrega Skillnest. **B27 continúa 2/3, U2.5 11/15**; no reindexar ni subir `.env`/`vectorstore/`.
- **Regla arquitectónica:** RAG para documentación relativamente estable y fuentes citables; las horas disponibles y las operaciones sobre citas requieren APIs autenticadas, control de tenant y validación del backend. No usar la base vectorial como autoridad de disponibilidad.
- **Seguridad:** jamás colocar claves, datos clínicos/personales, historiales reales de reservas o índices vectoriales locales en este repositorio público.

**Importante:** la integración productiva con Booking Core sigue pendiente. Las demostraciones existentes no constituyen reservas reales ni pruebas de autorización multi-tenant.
