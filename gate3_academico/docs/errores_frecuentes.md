# Errores frecuentes y cómo resolverlos

Todos los comandos se ejecutan dentro de `gate3_academico/`.

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| `port is already allocated` o `address already in use` al levantar | Otro programa usa 8900, 8910, 8911 u 8980. | Copia `.env.example` como `.env` en esta carpeta, cambia el puerto ocupado y vuelve a ejecutar `docker compose up -d --wait`. No detengas programas ajenos. |
| `Cannot connect to the Docker daemon` | Docker no está en marcha. | Inicia Docker Desktop (Windows, macOS) o el servicio Docker (Linux) y comprueba con `docker info`. |
| `docker: 'compose' is not a docker command` | Falta Compose v2. El antiguo `docker-compose` (con guion) no está soportado. | Actualiza Docker Desktop o instala el complemento Compose. |
| La construcción falla al descargar (`npm ci`, `pip install`, `Failed to fetch font`, `pull access denied`) | Sin acceso a npm, PyPI, Docker Hub o Google Fonts, o un proxy los bloquea. | Comprueba la conexión y repite `docker compose up -d --build --wait`. La construcción reanuda desde lo ya descargado. |
| `datos` termina con error `Refusing to run` | La tarea de datos solo acepta la base local de la demostración. | No cambies `DATABASE_URL` en `compose.yaml`. |
| En el navegador, las horas o la fecha de «mañana» no coinciden con el guion, o aparece una reserva de más | Los datos se cargaron un día anterior, o alguien envió el formulario de reserva. | `docker compose run --rm datos` y recarga la página. (`verificar` y `pruebas` restauran los datos solos antes de correr.) |
| Un servicio queda `unhealthy` o la agenda responde 500 tras reiniciar `base-datos` | Los demás servicios comparten la interfaz de red de `base-datos`; si se reinicia sola, la pierden. | `docker compose up -d --force-recreate --wait`. |
| El asistente responde «servicio documental no disponible» | El contenedor `documental` no está sano. | `docker compose ps -a` y `docker compose logs documental`; luego `docker compose up -d --wait`. |
| Quiero empezar de cero | Estado anterior de contenedores o datos. | `docker compose down -v` y luego `docker compose up -d --build --wait`. |
| La construcción es muy lenta en un equipo x86-64 o con poca memoria | La compilación de la agenda usa memoria y procesador. | Asigna al menos 4 GB a Docker Desktop. Esta plataforma no fue probada: ver el README. |
| En Windows PowerShell, `curl` muestra otra salida | `curl` es un alias de `Invoke-WebRequest`. | Usa el navegador, o `curl.exe`. |

Para ver qué está haciendo cada pieza: `docker compose logs agenda`, `docker compose logs documental`, `docker compose logs datos`. Los registros no contienen las preguntas de los clientes: llevan la traza, la ruta y el estado.
