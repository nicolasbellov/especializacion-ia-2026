# Referencia de la API — Booking Core AI

Generado por generar_api_md.py a partir de OpenAPI y peticiones ASGI ejecutadas con TestClient. No editar a mano.

Versión del contrato: 0.4.0. Base: http://127.0.0.1:8000.

Servicio academico de consulta documental y agenda ficticia de solo lectura. No gestiona reservas reales. Los errores HTTP de ruta 404 y metodo 405 usan el formato comun codigo/mensaje.

Alcance: API principal, no proxy de interfaz. Datos exclusivamente ficticios; sin servidor externo ni Gemini real. Swagger en /docs; contrato en /openapi.json.

Los comandos curl son para Bash (en Windows, Git Bash o Swagger con el mismo JSON). Los casos de configuración inválida o real sin clave requieren un laboratorio separado con la condición indicada; no modificar un servicio en ejecución.

Única normalización de respuestas: los UUID de trace_id y X-Trace-ID se sustituyen por <variable> conservando el prefijo, después de comprobar su igualdad y formato. El resto del cuerpo, HTTP y cabeceras seleccionadas se obtiene de la ejecución.

HTTP 200 es éxito de transporte: consultar estado y modo para distinguir respuesta, abstención y agenda ficticia. /salud no acredita conectividad con Gemini.

## GET /salud

Comprobar el servicio

Comprueba prerrequisitos locales, no conectividad ni calidad de Gemini.

Sin cuerpo de petición.

**Respuestas declaradas en OpenAPI**

| HTTP | Significado | Esquema |
|---|---|---|
| 200 | Successful Response | Salud |
| 500 | Fallo interno sin detalles sensibles. | ErrorRespuesta |
| 503 | Cadena no disponible | No detallado en OpenAPI |

**Ejemplos ejecutados**

#### E-01 · Servicio offline listo

Offline, desarrollo, sin clave, respaldo deshabilitado.

~~~bash
curl -s -i -X GET http://127.0.0.1:8000/salud
~~~

Respuesta: HTTP **200**.

Cabeceras relevantes:

~~~json
{
  "Content-Type": "application/json"
}
~~~

Cuerpo:

~~~json
{
  "estado": "ok",
  "modelo_activo": "simulado",
  "entorno": "desarrollo",
  "modelo": "sin clave"
}
~~~

#### E-02 · Cadena real sin clave

Modo real solicitado sin clave y sin respaldo. Falla antes de inicializar un proveedor.

~~~bash
curl -s -i -X GET http://127.0.0.1:8000/salud
~~~

Respuesta: HTTP **503**.

Cabeceras relevantes:

~~~json
{
  "Content-Type": "application/json"
}
~~~

Cuerpo:

~~~json
{
  "entorno": "desarrollo",
  "modelo": "sin clave",
  "estado": "error",
  "modelo_activo": "ninguno",
  "motivo": "falta la clave de Gemini"
}
~~~

#### E-03 · Configuración de entorno inválida

Contraprueba controlada: configuración ENTORNO inválida. Solo laboratorio.

~~~bash
curl -s -i -X GET http://127.0.0.1:8000/salud
~~~

Respuesta: HTTP **500**.

Cabeceras relevantes:

~~~json
{
  "Content-Type": "application/json"
}
~~~

Cuerpo:

~~~json
{
  "codigo": "error_interno",
  "mensaje": "Ocurrio un error inesperado."
}
~~~

## POST /consulta

Consultar el corpus o la agenda ficticia

Devuelve respuesta documental, agenda ficticia o abstencion; no ejecuta reservas.


**Cuerpo JSON** (obligatorio: sí)

| Campo | Tipo | Obligatorio | Regla | Descripción |
|---|---|---|---|---|
| `pregunta` | string | sí | 1 a 2000 caracteres | Pregunta sobre el corpus academico, de 1 a 2000 caracteres tras recortar espacios. No admite campos adicionales. |

No admite propiedades adicionales.

**Respuestas declaradas en OpenAPI**

| HTTP | Significado | Esquema |
|---|---|---|
| 200 | Successful Response | RespuestaAgenda o Respuesta |
| 422 | Entrada invalida. | ErrorRespuesta |
| 500 | Fallo interno sin detalles sensibles. | ErrorRespuesta |
| 503 | Modelo real no disponible; sin respaldo autorizado. | ErrorRespuesta |

**Ejemplos ejecutados**

#### E-04 · Consulta documental fundamentada

Offline, desarrollo, sin clave, respaldo deshabilitado.

~~~bash
curl -s -i -X POST http://127.0.0.1:8000/consulta -H "Content-Type: application/json" -d '{"pregunta": "¿Qué verificaciones y confirmación se requieren para modificar una cita?"}'
~~~

Respuesta: HTTP **200**.

Cabeceras relevantes:

~~~json
{
  "Content-Type": "application/json",
  "X-Trace-ID": "gate2-<variable>"
}
~~~

Cuerpo:

~~~json
{
  "estado": "RESPONDIDA",
  "respuesta": "Extracto del corpus ficticio: # Solicitud de cambio o reprogramación EJEMPLO FICTICIO. Ante una solicitud de cambiar una cita, el agente debe diferenciar una pregunta informativa de una instrucción transaccional. Para mostrar alternativas haría falta verificar identidad, titularidad de la reserva y disponibilidad actual a través del backend autorizado. Después de presentar opciones, cualquier operación de modificación requeriría una confirmación válida del usuario y una respuesta exitosa de la API transaccional. Ningún fragmento de RAG representa una autorización para mover la cita. Mientras la integración no exista, la respuesta honesta es que el asistente académico solo puede explicar el flujo simulado, no gestionar reservas reales. [1].\nFuentes citadas: [1] 03_reprogramacion.md",
  "fuentes": [
    "03_reprogramacion.md"
  ],
  "trace_id": "gate2-<variable>",
  "modo": "offline"
}
~~~

#### E-05 · Precio real sin evidencia

Offline, desarrollo, sin clave, respaldo deshabilitado.

~~~bash
curl -s -i -X POST http://127.0.0.1:8000/consulta -H "Content-Type: application/json" -d '{"pregunta": "¿Cuál es el precio vigente hoy de un corte en AES Barber?"}'
~~~

Respuesta: HTTP **200**.

Cabeceras relevantes:

~~~json
{
  "Content-Type": "application/json",
  "X-Trace-ID": "gate2-<variable>"
}
~~~

Cuerpo:

~~~json
{
  "estado": "SIN_EVIDENCIA",
  "respuesta": "No tengo documentación ficticia suficiente para fundamentar una respuesta. No puedo confirmar datos de la agenda real. No puedo confirmar el precio real ni la disponibilidad real. Consulta al personal de la barbería para obtener información verificada.",
  "fuentes": [],
  "trace_id": "gate2-<variable>",
  "modo": "offline"
}
~~~

#### E-06 · Agenda sintética de solo lectura

Offline, desarrollo, sin clave, respaldo deshabilitado.

~~~bash
curl -s -i -X POST http://127.0.0.1:8000/consulta -H "Content-Type: application/json" -d '{"pregunta": "¿Qué horas ficticias hay para DEMO-CORTE el 2030-01-15?"}'
~~~

Respuesta: HTTP **200**.

Cabeceras relevantes:

~~~json
{
  "Content-Type": "application/json",
  "X-Trace-ID": "agenda-<variable>"
}
~~~

Cuerpo:

~~~json
{
  "estado": "AGENDA_SIMULADA",
  "respuesta": "Horas ficticias disponibles: 10:00, 11:00. Agenda simulada de solo lectura; no confirma reservas reales.",
  "fuentes": [],
  "trace_id": "agenda-<variable>",
  "modo": "offline",
  "horarios": [
    "10:00",
    "11:00"
  ],
  "simulado": true
}
~~~

#### E-07 · Pregunta vacía

Offline, desarrollo, sin clave, respaldo deshabilitado.

~~~bash
curl -s -i -X POST http://127.0.0.1:8000/consulta -H "Content-Type: application/json" -d '{"pregunta": ""}'
~~~

Respuesta: HTTP **422**.

Cabeceras relevantes:

~~~json
{
  "Content-Type": "application/json"
}
~~~

Cuerpo:

~~~json
{
  "codigo": "entrada_invalida",
  "mensaje": "La peticion no cumple el formato esperado.",
  "campos": [
    {
      "campo": "pregunta",
      "problema": "Debe contener al menos 1 caracter."
    }
  ]
}
~~~

#### E-08 · Campo adicional no permitido

Offline, desarrollo, sin clave, respaldo deshabilitado.

~~~bash
curl -s -i -X POST http://127.0.0.1:8000/consulta -H "Content-Type: application/json" -d '{"pregunta": "hola", "extra": "fixture"}'
~~~

Respuesta: HTTP **422**.

Cabeceras relevantes:

~~~json
{
  "Content-Type": "application/json"
}
~~~

Cuerpo:

~~~json
{
  "codigo": "entrada_invalida",
  "mensaje": "La peticion no cumple el formato esperado.",
  "campos": [
    {
      "campo": "cuerpo",
      "problema": "No se admiten campos adicionales."
    }
  ]
}
~~~

#### E-09 · Cadena real indisponible sin respaldo

Modo real solicitado sin clave y sin respaldo. Falla antes de inicializar un proveedor.

~~~bash
curl -s -i -X POST http://127.0.0.1:8000/consulta -H "Content-Type: application/json" -d '{"pregunta": "¿Qué verificaciones y confirmación se requieren para modificar una cita?"}'
~~~

Respuesta: HTTP **503**.

Cabeceras relevantes:

~~~json
{
  "Content-Type": "application/json"
}
~~~

Cuerpo:

~~~json
{
  "codigo": "modelo_no_disponible",
  "mensaje": "La cadena real no esta disponible; no hay respaldo autorizado."
}
~~~

#### E-10 · Modo de servicio inválido

Contraprueba controlada: modo inválido. Solo laboratorio.

~~~bash
curl -s -i -X POST http://127.0.0.1:8000/consulta -H "Content-Type: application/json" -d '{"pregunta": "¿Qué verificaciones y confirmación se requieren para modificar una cita?"}'
~~~

Respuesta: HTTP **500**.

Cabeceras relevantes:

~~~json
{
  "Content-Type": "application/json"
}
~~~

Cuerpo:

~~~json
{
  "codigo": "error_interno",
  "mensaje": "Ocurrio un error inesperado."
}
~~~

## Errores transversales

HTTP 404 para rutas no registradas y 405 para métodos no permitidos; no son operaciones nuevas en OpenAPI. En 405 se conserva Allow.

#### E-11 · Ruta no registrada

Offline, desarrollo, sin clave, respaldo deshabilitado.

~~~bash
curl -s -i -X GET http://127.0.0.1:8000/ruta-inexistente
~~~

Respuesta: HTTP **404**.

Cabeceras relevantes:

~~~json
{
  "Content-Type": "application/json"
}
~~~

Cuerpo:

~~~json
{
  "codigo": "no_encontrado",
  "mensaje": "El recurso solicitado no existe."
}
~~~

#### E-12 · Método no permitido

Offline, desarrollo, sin clave, respaldo deshabilitado.

~~~bash
curl -s -i -X GET http://127.0.0.1:8000/consulta
~~~

Respuesta: HTTP **405**.

Cabeceras relevantes:

~~~json
{
  "Content-Type": "application/json",
  "Allow": "POST"
}
~~~

Cuerpo:

~~~json
{
  "codigo": "metodo_no_permitido",
  "mensaje": "El metodo no esta permitido para este recurso."
}
~~~

## Esquemas del contrato

### CampoInvalido

| Campo | Tipo | Obligatorio | Regla | Descripción |
|---|---|---|---|---|
| `campo` | string | sí | sin restriccion | Campo permitido o zona generica de la peticion. |
| `problema` | string | sí | sin restriccion | Descripcion segura y estable de la regla incumplida. |

### Consulta

| Campo | Tipo | Obligatorio | Regla | Descripción |
|---|---|---|---|---|
| `pregunta` | string | sí | 1 a 2000 caracteres | Pregunta sobre el corpus academico, de 1 a 2000 caracteres tras recortar espacios. No admite campos adicionales. |

No admite propiedades adicionales.

### ErrorRespuesta

| Campo | Tipo | Obligatorio | Regla | Descripción |
|---|---|---|---|---|
| `codigo` | string | sí | sin restriccion | Codigo estable del error HTTP. |
| `mensaje` | string | sí | sin restriccion | Explicacion segura para el consumidor. |
| `campos` | array de CampoInvalido o null | no | sin restriccion | Detalle por campo solo cuando aplica. |

### Respuesta

| Campo | Tipo | Obligatorio | Regla | Descripción |
|---|---|---|---|---|
| `estado` | string | sí | valores: "RESPONDIDA", "SIN_EVIDENCIA", "CONTEXTO_LISTO", "REQUIERE_REVISION", "REVISAR_CITAS" | Estado funcional documental del procesamiento, no codigo HTTP. |
| `respuesta` | string | sí | sin restriccion | Respuesta fundamentada o abstencion explicita. |
| `fuentes` | array de string | sí | sin restriccion | Solo documentos efectivamente citados; vacia si no hay. |
| `trace_id` | string | sí | sin restriccion | Identificador de trazabilidad de esta consulta. |
| `modo` | string | sí | valores: "offline", "real", "respaldo" | Offline es simulacion deliberada; respaldo reemplaza la cadena real; real selecciona Gemini e indice academico. |

No admite propiedades adicionales.

### RespuestaAgenda

| Campo | Tipo | Obligatorio | Regla | Descripción |
|---|---|---|---|---|
| `estado` | string | sí | valor: "AGENDA_SIMULADA" | Consulta de agenda ficticia de solo lectura. |
| `respuesta` | string | sí | sin restriccion | Respuesta fundamentada o abstencion explicita. |
| `fuentes` | array de string | sí | sin restriccion | Solo documentos efectivamente citados; vacia si no hay. |
| `trace_id` | string | sí | sin restriccion | Identificador de trazabilidad de esta consulta. |
| `modo` | string | sí | valores: "offline", "real", "respaldo" | Offline es simulacion deliberada; respaldo reemplaza la cadena real; real selecciona Gemini e indice academico. |
| `horarios` | array de string | sí | sin restriccion | Franjas libres del fixture; nunca horarios reales. |
| `simulado` | boolean | sí | valor: true | Identifica expresamente los datos como ficticios. |

No admite propiedades adicionales.

### Salud

| Campo | Tipo | Obligatorio | Regla | Descripción |
|---|---|---|---|---|
| `estado` | string | sí | valor: "ok" | Proceso HTTP disponible; no certifica conectividad con Gemini ni el indice. |
| `modelo_activo` | string | sí | valores: "simulado", "real", "respaldo" | Cadena seleccionada por configuracion y prerrequisitos locales; no certifica Gemini. |
| `entorno` | string | sí | valores: "desarrollo", "produccion" | Valor validado de la variable ENTORNO, desarrollo por omision; produccion es una opcion de configuracion, no una acreditacion productiva. |
| `modelo` | string | sí | valores: "configurado", "sin clave" | Presencia de variable de entorno; no acredita validez ni conexion al modelo. |

## Interpretación de errores

El esquema ErrorRespuesta define codigo, mensaje y campos cuando corresponde. El 503 de GET /salud es una excepción al formato común: su cuerpo real se muestra en E-02; OpenAPI no declara ese esquema detallado. No inferir éxito de generación por HTTP 200. Los estados funcionales declarados no necesariamente tienen un ejemplo alcanzable en el laboratorio.
