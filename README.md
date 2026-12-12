# 3D Room Planner

Plan a room in 3D with real products curated from online retailers and local shops. Start with an empty room drawn to entered dimensions or open a labeled mock room shell from an approved photo fixture. Arrange products in a private project, start from a template, and share an image or a link with a product list that others can use to find the items or copy the design.

The current scope is a proof of concept with Sign in with Google and authorized fixtures. The Django backend under `product_backend/` provides the room, scene revision, Mock Photo, catalog, template, share and simulated checkout APIs. Guests can read a published design. Editing and checkout require sign-in. The browser app scaffold is under `product_frontend/`; editor and browser integration work remain open.

## Technology and setup

| Layer | Baseline |
| --- | --- |
| Backend scaffold | Python 3.14+, Django and Django REST Framework as pinned in [pyproject.toml](product_backend/pyproject.toml) and uv.lock |
| Application services | PostgreSQL and Celery with Redis, using the existing backend foundation |
| Browser editor | Proposed Next.js, TypeScript, Three.js and React Three Fiber |
| Reconstruction | Proposed isolated Python/CUDA runtime, pinned 3D-RE-GEN integration and provider adapters |
| Artifacts | Proposed private S3-compatible object storage |

For scaffold prerequisites, installation, migration and development commands, see [backend README](product_backend/README.md). The backend declares environment settings in [.env.example](product_backend/.env.example). For browser setup and checks, see the [frontend README](product_frontend/README.md). AI and storage bootstrap commands will be established in their implementation tasks. Provider credentials belong in runtime secret configuration.

## Docker Compose and CI/CD handoff

The default [Compose stack](compose.yml) builds two application images. Run from the repository root with the settings in [.env.example](.env.example).

```sh
docker compose up -d --build --wait
docker compose ps
```

Open Room Planner at http://localhost:3000/. Use **ลองจัดห้อง** to open the bundled [Habitat Furniture MVP](product_frontend/demos/furniture-mvp/README.md). The demo saves layouts in the browser. Signed-in Room Planner projects use Django and Scene v1.

Next.js serves port 3000 and forwards browser API calls to Django on the Compose network. Django serves port 8000. Compose starts PostgreSQL, Redis, MinIO and the Celery services, initializes the private bucket and applies migrations. MinIO uses ports 9000 and 9001.

Build either image independently from the repository root. Set the frontend build argument to the backend origin reachable from the container. Next.js records this value in the built proxy configuration.

```sh
docker build --target backend -t room-planner-backend ./product_backend
docker build --build-arg BACKEND_ORIGIN=http://web:8000 -t room-planner-frontend ./product_frontend
```

The local Compose build and the Cloud Run image include the Furniture MVP at `/design-room/` with bundled assets under `/furniture-mvp/`. The independent frontend build and standalone bundle Compose profile omit the demo. `NEXT_PUBLIC_FURNITURE_DEMO` is a build argument.

For backend-only development or the backend suite, use [compose.backend.yml](compose.backend.yml). Use a separate project name for test volumes.

```sh
docker compose -f compose.backend.yml up -d --build
docker compose -p room-planner-tests -f compose.backend.yml run --rm --build backend-tests
```

When running tests alongside the local stack, give the test stack unused host ports through `MINIO_API_BIND` and `MINIO_CONSOLE_BIND`.

The [bundle](compose.bundle.yml) uses separate PostgreSQL and Redis volumes and an existing S3-compatible bucket. Set `DJANGO_UPLOAD_BUCKET`, `DJANGO_UPLOAD_S3_ENDPOINT` (or `BUNDLE_S3_ENDPOINT` for Compose), and the bucket credentials. Set `DJANGO_UPLOAD_S3_PUBLIC_ENDPOINT` for browser access when it differs from the internal endpoint, and allow the browser origin in the bucket's CORS settings. The bundle does not provision the bucket. Moving projects between layouts requires restoring the PostgreSQL data and copying the corresponding storage objects if the bucket changes.

Use CI/CD secrets or a secret manager for `DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD`, `MINIO_ROOT_PASSWORD`, and any Google OAuth or S3 credentials. Inject the deployment values through the shell environment or a protected Compose env file. Keep real credentials out of the repository and image. A standalone bundle deployment needs the resolved runtime settings supplied by Compose, including the database, Redis and external S3 settings.

For a team demo with its own URL, set `DJANGO_DEBUG=False` and configure `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`, `DJANGO_LOGIN_SUCCESS_URL`, `DJANGO_LOGIN_FAILURE_URL`, `DJANGO_UPLOAD_S3_PUBLIC_ENDPOINT` and `MINIO_CORS_ORIGINS` for that URL and its browser-accessible S3 endpoint. Include `web` for the internal proxy destination and loopback hosts for local health checks. For Google sign-in, set `DJANGO_GOOGLE_CLIENT_ID`, `DJANGO_GOOGLE_CLIENT_SECRET` and `DJANGO_GOOGLE_REDIRECT_URI`. Register the exact callback URI with Google. Host bindings default to loopback and can be set per service in the environment template. These Compose profiles retain their local/demo topology.

To seed the two local starter products and the two room templates, run `docker compose exec web python manage.py seed_room_planner_demo --owner <staff-username>` with an existing active Django staff account. The models are original size proxies. Product dimensions and seller details are recorded in the [frontend handoff](docs/BACKEND-HANDOFF.md). Mock Photo uses the bundled synthetic reference image at `/api/v1/mock-photo/reference/`. Set `DJANGO_MOCK_PHOTO_ENABLED=False` in `.env` to pause new submissions.

The Cloud Run image seeds the same two starter products after startup using `seed_room_planner_demo --catalog-only`. The saved-project editor uses this Django catalog. The Furniture MVP uses its bundled catalog.

## Repository entry points

| Path | Purpose |
| --- | --- |
| [AGENTS.md](AGENTS.md) | Repository-wide instructions for frontend and backend work |
| [SPEC.md](SPEC.md) | Scope, requirement IDs and decision register |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Component and deployment design |
| [specs/](specs/) | Feature contracts and acceptance criteria |
| [docs/](docs/) | API, data model, business rules, security and terms |
| [Design tokens](docs/DESIGN-TOKENS.md) | Hongchan design exploration and six theme options |
| [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) | Technical sequence and release gates |
| [plans/](plans/) | Roadmap, tasks and verification |
| [product_backend/](product_backend/) | Existing backend scaffold |
| [product_frontend/](product_frontend/) | Next.js browser scaffold |
