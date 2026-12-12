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

Give the CI/CD team the repository URL and commit containing [the Dockerfile](product_backend/Dockerfile), [the full-stack Compose file](compose.yml), [the backend Compose file](compose.backend.yml), and [the Compose environment template](.env.example). The full-stack build uses both application directories and the startup scripts under `product_backend/container/`.

Run from the repository root. Copy `.env.example` to `.env` for local use. The full stack starts Next.js on port 3000, Django on port 8000, and MinIO on ports 9000 and 9001. Startup initializes the private bucket and applies database migrations. Data persists in Docker volumes.

```sh
docker compose --env-file .env up -d --build --wait
docker compose ps
```

Open Room Planner at http://localhost:3000/. Compose starts one container named by the `web` service. Supervisor manages Next.js, Django, PostgreSQL, Redis, MinIO, Celery Beat and three Celery workers. Next.js proxies browser API requests to Django within the container.

If you previously ran the split stack, stop it first with `docker compose -f compose.backend.yml down`. The bundled stack starts with fresh persistent volumes. The split stack can still open its original volumes after you stop the bundle. Moving existing projects requires a PostgreSQL dump and restore together with the matching MinIO objects. The original PostgreSQL volume uses Alpine and the bundle uses Debian.

For an image build without Compose, supply the named frontend build context and select the full-stack target.

```sh
docker buildx build --load --target all-in-one --build-context frontend=./product_frontend -t room-planner:demo ./product_backend
```

For backend-only development and CI tests, use the split stack. Stop the bundle first to free Django and MinIO's host ports. Run the tests under a separate project name to use isolated test volumes.

```sh
docker compose --env-file .env -f compose.backend.yml up -d --build
docker compose --env-file .env -p room-planner-tests -f compose.backend.yml run --rm --build backend-tests
```

Use CI/CD secrets or a secret manager for `DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD`, `MINIO_ROOT_PASSWORD`, and any Google OAuth or S3 credentials. Inject the deployment values through the shell environment or a protected Compose env file. Keep real credentials out of the repository and image. A standalone container deployment needs the resolved runtime settings supplied by Compose, including the database, Redis and S3 URLs and the MinIO CORS setting.

For a team demo with its own URL, set `DJANGO_DEBUG=False` and configure `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`, `DJANGO_LOGIN_SUCCESS_URL`, `DJANGO_LOGIN_FAILURE_URL`, `DJANGO_UPLOAD_S3_PUBLIC_ENDPOINT` and `MINIO_CORS_ORIGINS` for that URL and its browser-accessible S3 endpoint. Include `localhost` in the full-stack allowed hosts for the internal health check. For Google sign-in, set `DJANGO_GOOGLE_CLIENT_ID`, `DJANGO_GOOGLE_CLIENT_SECRET` and `DJANGO_GOOGLE_REDIRECT_URI`. Register the exact callback URI with Google. Host bindings default to loopback and can be set per service in the environment template. These Compose profiles retain their local/demo topology.

To seed the two local starter products and the two room templates, run `docker compose exec web python manage.py seed_room_planner_demo --owner <staff-username>` with an existing active Django staff account. The models are original size proxies. Product dimensions and seller details are recorded in the [frontend handoff](docs/BACKEND-HANDOFF.md). Mock Photo uses the bundled synthetic reference image at `/api/v1/mock-photo/reference/`. Set `DJANGO_MOCK_PHOTO_ENABLED=False` in `.env` to pause new submissions.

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
