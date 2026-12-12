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

## Local Docker Compose

From the repository root, run `docker compose up --build -d`. Compose starts PostgreSQL, Redis, MinIO, the Django API, Celery Beat and separate workers for Mock Photo, job control and media maintenance. It applies database migrations and initializes the private MinIO bucket before starting the API. The API is available at `http://localhost:8000/api/v1/` using the routes in [OpenAPI](product_backend/product_backend/openapi.json). Data persists in Docker volumes. View logs with `docker compose logs -f` and stop services with `docker compose down`.

For Google sign-in, set `DJANGO_GOOGLE_CLIENT_ID`, `DJANGO_GOOGLE_CLIENT_SECRET` and `DJANGO_GOOGLE_REDIRECT_URI` in the shell or a root `.env` file before starting Compose. Register the same callback URI with the Google OAuth client. This Compose configuration is intended for local development.

MinIO is bound to localhost on ports 9000 (S3) and 9001 (console). The default private bucket is `task04-private`. Existing local uploads use the same volume after consolidation.

Run `docker compose run --rm --build backend-tests` for the backend test suite. To select files, append `/opt/venv/bin/python -m pytest` and their paths, for example `tests/test_uploads.py`. Run `docker compose exec web python manage.py cleanup_uploads` to reconcile eligible staging data.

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
