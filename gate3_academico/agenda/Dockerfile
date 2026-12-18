# Booking Core · edicion academica: la agenda publica con el asistente integrado.
# Contexto de construccion: la carpeta gate3_academico (ver compose.yaml).
# Imagen base fijada por version y por huella; dependencias fijadas por package-lock.json (npm ci).
FROM node:26.15.0-bookworm-slim@sha256:4a5807762790d6e489c993634938788d597859e636be4c5219f4f3690119ba2f

ENV NEXT_TELEMETRY_DISABLED=1 \
    npm_config_update_notifier=false \
    npm_config_fund=false \
    npm_config_audit=false

WORKDIR /app

# «npm ci» instala exactamente el candado y, al terminar, genera el cliente de Prisma.
COPY agenda/package.json agenda/package-lock.json agenda/prisma.config.ts ./
COPY agenda/prisma/ prisma/
RUN npm ci --include=dev

COPY agenda/ .

# La compilacion no abre ninguna conexion: la direccion solo debe existir.
# No es un secreto: es la base local y desechable de la demostracion.
RUN DATABASE_URL=postgresql://demo_local:demo_local@127.0.0.1:5544/booking_core_ai_demo \
    NODE_ENV=production npx next build \
 && chown -R node:node /app/.next

# El verificador de la demostracion viaja en la imagen: no se monta ninguna carpeta del equipo.
COPY reproduccion/ /reproduccion/

ENV NODE_ENV=production
USER node
EXPOSE 3000

HEALTHCHECK --interval=5s --timeout=4s --retries=12 \
    CMD node -e "fetch('http://127.0.0.1:3000/book/barberia-demo').then(r=>process.exit(r.ok?0:1),()=>process.exit(1))"

CMD ["node", "node_modules/next/dist/bin/next", "start", "-H", "0.0.0.0", "-p", "3000"]
