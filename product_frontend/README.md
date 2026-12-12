# Room Planner frontend

Next.js App Router with TypeScript. Three.js and React Three Fiber are installed for the planned editor; editor behavior and Scene v1 integration are not implemented yet.

## Local development

1. Start the backend stack from the repository root: `docker compose up --build -d`.
2. In this directory run `npm ci`, then `npm run dev`. Open http://localhost:3000.
3. To use a different local backend, copy `.env.example` to `.env.local` and set `BACKEND_ORIGIN`. This server-side setting must point to a trusted backend. `/api/*` is rewritten to it so browser requests use the frontend origin.

Run `npm run lint`, `npm run typecheck`, and `npm run build` for scaffold checks. Use a supported Node.js LTS version.

The local proxy is a development integration aid, not an approved deployment topology. Google OAuth callback and success destinations must be configured for the environment before end-to-end sign-in can work. See [backend handoff](../docs/BACKEND-HANDOFF.md) for the session, CSRF, scene, and API contracts. Browser acceptance, Scene v1 fixtures, and editor functionality remain open under TASK-02 and TASK-07.

## Dependency record

The new npm lockfile pins the complete frontend dependency tree for reproducible installs. Next.js (MIT) provides the browser application and server-side development proxy; React and React DOM (MIT) provide the UI runtime. Three.js (MIT) and React Three Fiber (MIT) are browser-side foundations for the planned 3D editor. TypeScript and the React, Node and Three.js type packages (Apache-2.0 or MIT as published) provide development-time type checking. ESLint and eslint-config-next (MIT) provide development-time linting. These packages stay in the frontend runtime or tooling and do not add dependencies to Django or the AI worker.
