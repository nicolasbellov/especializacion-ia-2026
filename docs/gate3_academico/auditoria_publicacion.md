# Auditoría de publicación del release académico

Qué se revisó antes de proponer la publicación de `gate3_academico/`, y qué se encontró. Fecha: 18/12/2026.

## 1. La dependencia con Booking Core

La integración V3 corre dentro de **Booking Core**, la plataforma de reservas de Core Systems Lab. Su repositorio es privado, no tiene licencia de código abierto y contiene documentos y recursos de comercios reales. No se puede publicar ni pedir a quien evalúa que lo tenga.

Para que la demostración sea reproducible se armó **Booking Core · edición académica**: el subconjunto mínimo que necesita la agenda pública con el asistente.

| Dato | Valor |
|---|---|
| Archivos de Booking Core en su repositorio | 647 |
| Archivos en la edición académica | 75: los que alcanza el cierre de importaciones desde la agenda pública, el asistente, sus pruebas y la carga de datos |
| De ellos, propios de Booking Core | 60 (8.116 líneas): agenda pública, motor de disponibilidad, esquema y migraciones de la base |
| De ellos, del proyecto académico | 15 (4.064 líneas): el asistente, sus pruebas y los datos sintéticos |
| Idénticos al origen | 71 |
| Adaptados | 4, declarados en [edicion_academica.md](../../gate3_academico/docs/edicion_academica.md) y en `agenda/procedencia.json` |
| Fuera de la edición | Paneles internos, autenticación, correo, pagos, configuración y recursos de comercios, despliegue |

**Autorización.** El código de Booking Core no es de libre uso. Nicolás Bello, responsable de Booking Core, autorizó el 18 de diciembre de 2026 su distribución en este release, solo para la evaluación académica. El aviso de derechos está en [agenda/AVISO.md](../../gate3_academico/agenda/AVISO.md). Esa autorización no cubre otros usos ni el resto de Booking Core.

## 2. Secretos y credenciales

| Revisión | Resultado |
|---|---|
| `buscar_secretos.py` del Capstone (el verificador certificado, sin modificar) | SEC-1 a SEC-4 pasan |
| gitleaks 8.30.1 sobre `gate3_academico/` | 0 hallazgos |
| Archivos `.env`, claves o tokens versionados | Ninguno. Solo `.env.example`, con cuatro números de puerto. |
| Credenciales de la base de datos | Las de una base desechable local, que no publica su puerto y solo existe dentro de Compose. No son un secreto. |

Un falso positivo, declarado: el verificador certificado marca cualquier nombre terminado en `TOKENS`. La edición académica renombra una constante del intérprete (`SERVICE_STOP_TOKENS` pasa a `SERVICE_STOP_WORDS`). Es una de las cuatro adaptaciones; el verificador no se tocó.

## 3. Datos de clientes y de comercios

| Revisión | Resultado |
|---|---|
| Correos, RUT, teléfonos reales, nombres de comercios o de clientes | Correos, RUT, teléfonos reales y datos de clientes: ninguno. Los teléfonos son de relleno (`+56912345678`) y los nombres del seed, inventados. Nombres de comercios: uno, dentro de un identificador de código de la herramienta de extracción; esta fila decía «Ninguno» en la etiqueta `gate3-academico-1.0` y se corrigió después: ver la [fe de erratas](fe_de_erratas.md). |
| Registro de comercios de Booking Core (`tenant-sites.ts`) | Se entrega vacío: es una de las cuatro adaptaciones. |
| Recursos de comercios (logos, fotos, documentos) | No se copió ninguno. |
| Datos de Aesthetic Barber | Ninguno. Es un negocio real que usa Booking Core; la demostración usa una «Barbería Demo» sintética. |
| Migraciones de la base | Solo estructura: no traen filas. |

## 4. Rutas, equipo y servicios externos

| Revisión | Resultado |
|---|---|
| Rutas absolutas o del equipo del autor (`/Users/...`) | Ninguna |
| Montajes de carpetas del equipo | Ninguno: todo va dentro de las imágenes |
| Servicios de producción (Supabase, Vercel, dominios de Booking Core) | Ninguna referencia |
| Llamadas a servicios de pago | Ninguna. El modo offline no usa Gemini ni otro proveedor. |
| Dependencias | Versiones exactas en `package.json` y `package-lock.json`; imágenes base de la agenda y la base de datos fijadas por versión y huella |
| Archivos de más de 200 KB | Ninguno |

## 5. Lo que queda fuera de esta auditoría

- El Capstone (todo lo que no es `gate3_academico/`) ya estaba publicado y certificado en `daa03b4`; aquí no se volvió a auditar más que con sus propios verificadores.
- La película no se versiona en el repositorio por su tamaño. Sí se versionan su guion, sus subtítulos, su registro de medición y las fichas de sus tomas.
