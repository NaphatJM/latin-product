# Room Planner frontend

Next.js App Router with TypeScript. The browser slice connects project creation and product browsing to the backend and embeds the 3D furniture planner in project pages.

## Local development

The default Compose stack starts the separate frontend image. Sign in and open a project with a room to use the original 3D workspace inside Hongchan. To use the standalone Next.js development server, stop the Compose frontend and follow these steps.

1. Start the split backend stack from the repository root: `docker compose -f compose.backend.yml up --build -d`.
2. In this directory, merge `assets/`, `models/` and the top-level JSON files from `demos/furniture-mvp/` into `public/furniture-mvp/`. The Compose build copies these assets automatically. Run `npm ci`, then `npm run dev` and open http://localhost:3000.
3. To use a different local backend, copy `.env.example` to `.env.local` and set `BACKEND_ORIGIN`. This server-side setting must point to a trusted backend. `/api/*` is rewritten to it so browser requests use the frontend origin.

The default Google callback and success route use `localhost`. In development, requests to `127.0.0.1:3000` redirect to `localhost:3000` before a page renders, so sign-in and browser history use the same host. This redirect is only for the local development server; a different environment must configure matching browser, callback and success hosts.

Run `npm run lint`, `npm run typecheck`, and `npm run build` for scaffold checks. Use a supported Node.js LTS version.

The local proxy is a development integration aid, not an approved deployment topology. Google OAuth callback and success destinations must be configured for the environment before end-to-end sign-in can work. See [backend handoff](../docs/BACKEND-HANDOFF.md) for the session, CSRF, scene, and API contracts. Browser acceptance, Scene v1 fixtures, and editor functionality remain open under TASK-02 and TASK-07.

## Dependency record

The new npm lockfile pins the complete frontend dependency tree for reproducible installs. Next.js (MIT) provides the browser application and server-side development proxy; React and React DOM (MIT) provide the UI runtime. Three.js (MIT) and React Three Fiber (MIT) are browser-side foundations for the planned 3D editor. TypeScript and the React, Node and Three.js type packages (Apache-2.0 or MIT as published) provide development-time type checking. ESLint and eslint-config-next (MIT) provide development-time linting. These packages stay in the frontend runtime or tooling and do not add dependencies to Django or the AI worker.

## Project structure

The frontend follows the reference project's App Router organization while keeping its own Django session and Scene v1 contracts:

| Path | Responsibility |
| --- | --- |
| `src/app/` | Route entry points, application layout and global styles. Keep route files small. |
| `src/app/_components/` | Components specific to the home route, including the editor and room geometry. Private folders do not create routes. |
| `src/app/signin/` | Sign-in route. Place route-specific components beside their route as they grow. |
| `src/app/_components/habitat-editor.tsx` | Original furniture planner embedded in the project page. |
| `src/app/_components/scene-editor.tsx` | Scene v1 editor implementation and read-only shared scene viewer. |
| `src/lib/` | Shared browser integration helpers, including the same-origin API and CSRF handling. |
| `public/room-studio/` | Original standalone Room Studio reference assets. |
| `demos/furniture-mvp/` | Standalone Habitat and Three.js development references with bundled assets. |
| `tests/` | Frontend checks, including Scene v1 room geometry. |

As features grow, keep route-specific code near its route; move components or types into shared directories only when multiple features need them. Do not copy the reference application's authentication, API transport or dependencies without a corresponding project contract.

## Current browser slice

The home screen reads the active session, lists projects and curated products, creates rectangular manual rooms, and verifies scene access through the same-origin API. The project workspace embeds the original furniture planner. Shared designs render through Scene v1.

The frontend uses preset A as its initial implementation in `src/app/tokens.css`; this is a working baseline, not a decision to remove the other explored options. Anuphan, Playpen Sans Thai, Caprasimo, Figtree and Recursive are installed via Fontsource (OFL-1.1), bundled in the browser build, and pinned in `package-lock.json`. They provide Thai body, display, wordmark, Latin and numeric type respectively. The app does not yet implement the other theme presets or a theme picker.

## Integrated scene editor

The embedded workspace uses the original renderer, styles, sample rooms, furniture library, templates and local controls. Save layout writes to the browser under a project-specific key. Scene v1 integration and browser acceptance remain open under TASK-02 and TASK-07.

The product UI bundles IBM Plex Sans Thai through the pinned @fontsource/ibm-plex-sans-thai dependency in the frontend lockfile. The font uses the SIL Open Font License 1.1 and is served from the Next.js frontend to match the reference typography.
