# Room Planner frontend

Next.js App Router with TypeScript. The browser slice connects project creation, catalog browsing and an integrated 3D editor to the backend.

## Local development

The default Compose stack starts the separate frontend image and renders the local Habitat editor as a React workspace on `/design-room/`. It shares the renderer and assets with the standalone Furniture MVP and saves layouts in the browser. To use the standalone Next.js development server, stop the Compose frontend and follow these steps.

1. Start the split backend stack from the repository root: `docker compose -f compose.backend.yml up --build -d`.
2. In this directory run `npm ci`, then `npm run dev`. Open http://localhost:3000.
3. To use a different local backend, copy `.env.example` to `.env.local` and set `BACKEND_ORIGIN`. This server-side setting must point to a trusted backend. `/api/*` is rewritten to it so browser requests use the frontend origin.

The default Google callback and success route use `localhost`. In development, sign-in started at `127.0.0.1:3000` first redirects to `localhost:3000`, so the host-only login session is sent to the callback. This redirect is only for the local development server; a different environment must configure matching browser, callback and success hosts.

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
| `src/app/design-room/` | React workspace for the local Habitat editor. |
| `src/lib/` | Shared browser integration helpers, including the same-origin API and CSRF handling. |
| `public/room-studio/` | Original standalone Room Studio reference assets. |
| `demos/furniture-mvp/` | Habitat and the earlier Three.js prototype with bundled assets. The local Compose build opts in with `NEXT_PUBLIC_FURNITURE_DEMO=true`. |
| `tests/` | Frontend checks, including Scene v1 room geometry. |

As features grow, keep route-specific code near its route; move components or types into shared directories only when multiple features need them. Do not copy the reference application's authentication, API transport or dependencies without a corresponding project contract.

## Current browser slice

The home screen reads the active session, lists projects and curated products, creates a rectangular manual room, and opens a Scene v1 editor through the same-origin API. The original standalone source remains in `public/room-studio/` as a reference, while the integrated editor uses Scene v1. Full browser acceptance remains open under TASK-02 and TASK-07.


The frontend uses preset A as its initial implementation in `src/app/tokens.css`; this is a working baseline, not a decision to remove the other explored options. Anuphan, Playpen Sans Thai, Caprasimo, Figtree and Recursive are installed via Fontsource (OFL-1.1), bundled in the browser build, and pinned in `package-lock.json`. They provide Thai body, display, wordmark, Latin and numeric type respectively. The app does not yet implement the other theme presets or a theme picker.

## Integrated scene editor

Open a project to use the themed editor with approved GLB assets, orbit and preset views, object selection, placement, numeric transforms, session undo/redo and revision saves. The interaction design builds on the separately developed Room Studio source while keeping Scene v1 as the project format. Catalog models are locally approved size proxies. Asset load failures are reported and signed URLs are renewed while the editor is open. The editor retains a draft on conflicts and offers explicit reload or reapply. Unsaved navigation prompts before discarding changes. Manual room geometry renders Scene v1 openings, and catalog items can be dragged into the room. Full browser conformance, other original simulator controls, model fixture review and comprehensive browser acceptance remain open under TASK-02 and TASK-07.

The product UI bundles IBM Plex Sans Thai through the pinned @fontsource/ibm-plex-sans-thai dependency in the frontend lockfile. The font uses the SIL Open Font License 1.1 and is served from the Next.js frontend to match the reference typography.
