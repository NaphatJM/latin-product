FROM node:24-trixie-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci
COPY . .

ARG BACKEND_ORIGIN=http://web:8000
ENV NEXT_TELEMETRY_DISABLED=1 FRONTEND_STANDALONE=true
RUN mkdir -p public/furniture-mvp \
    && cp -R demos/furniture-mvp/assets demos/furniture-mvp/models public/furniture-mvp/ \
    && cp demos/furniture-mvp/*.json public/furniture-mvp/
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
