# 3D Room Planner

Plan a room in 3D with real products curated from online retailers and local shops. Start with an empty room drawn to entered dimensions or open a labeled mock room shell from an approved photo fixture. Arrange products in a private project, start from a template, and share an image or a link with a product list that others can use to find the items or copy the design.

The current scope is a proof of concept with Sign in with Google and authorized fixtures. Guests can open a shared link. Editing and simulated checkout require sign-in. Checkout demonstrates one payment confirmation for a multi-shop cart with no real charge or supplier order. The repository contains a Django backend scaffold under `product_backend/`. Product workflows described here are planned.

## Technology and setup

| Layer | Baseline |
| --- | --- |
| Backend scaffold | Python 3.14+, Django and Django REST Framework as pinned in [pyproject.toml](product_backend/pyproject.toml) and uv.lock |
| Application services | PostgreSQL and Celery with Redis, using the existing backend foundation |
| Browser editor | Proposed Next.js, TypeScript, Three.js and React Three Fiber |
| Reconstruction | Proposed isolated Python/CUDA runtime, pinned 3D-RE-GEN integration and provider adapters |
| Artifacts | Proposed private S3-compatible object storage |

For scaffold prerequisites, installation, migration and development commands, see [backend README](product_backend/README.md). The backend declares environment settings in [.env.example](product_backend/.env.example). Browser, AI and storage bootstrap commands will be established in their implementation tasks. Provider credentials belong in runtime secret configuration.

## Repository entry points

| Path | Purpose |
| --- | --- |
| [AGENTS.md](AGENTS.md) | Repository-wide instructions for frontend and backend work |
| [SPEC.md](SPEC.md) | Scope, requirement IDs and decision register |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Component and deployment design |
| [specs/](specs/) | Feature contracts and acceptance criteria |
| [docs/](docs/) | API, data model, business rules, security and terms |
| [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) | Technical sequence and release gates |
| [plans/](plans/) | Roadmap, tasks and verification |
| [product_backend/](product_backend/) | Existing backend scaffold |
