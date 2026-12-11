# 3D Room Reconstruction Web Platform

Turn one room photo into an editable browser scene with a room shell and separate 3D furniture. The platform helps a pilot user start a layout without modeling each item manually. It supports background reconstruction, object editing, revisioned saves and GLB export.

The pilot is internal and operator-provisioned. The project is at the specification and technical feasibility stage. The repository contains a Django backend scaffold under `product_backend/`. Product workflows described here are planned.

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
