FROM node:24-trixie-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci
COPY . .

ARG BACKEND_ORIGIN=http://web:8000
ARG NEXT_PUBLIC_FURNITURE_DEMO=false
ENV NEXT_TELEMETRY_DISABLED=1 FRONTEND_STANDALONE=true
RUN if [ "$NEXT_PUBLIC_FURNITURE_DEMO" = "true" ]; then \
      cp -R demos/furniture-mvp public/ && rm public/furniture-mvp/README.md public/furniture-mvp/threejs/README.md public/furniture-mvp/START_LOCALHOST.bat; \
    fi
RUN npm run build

FROM node:24-trixie-slim AS frontend
WORKDIR /app
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 HOSTNAME=0.0.0.0
COPY --from=build --chown=node:node /app/.next/standalone ./
COPY --from=build --chown=node:node /app/.next/static ./.next/static
COPY --from=build --chown=node:node /app/public ./public
USER node
EXPOSE 3000
CMD ["node", "server.js"]
