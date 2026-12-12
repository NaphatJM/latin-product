# Repository audit: Blender MCP transition

Audit date: 2026-12-12  
Scope: read-only inspection of the checkout at `D:\YWC21\latin-product`  
Current branch: `assets/model`

## Executive summary

The checkout is documentation plus a Django backend scaffold. It contains no frontend application, Blender files, Blender MCP configuration, modeling worker, GLB asset, scene fixture, or implemented product API. The documented target architecture is ahead of the checked-in implementation.

The working tree is clean. The visible branches `assets/model`, `main`, `backup/before-mcp-refactor`, and `origin/main` all resolve to `c7073e8`. The visible history has two commits, both authored by Naphat Junmuang. No divergence or merge conflict is observable in this clone. A remote query was attempted but could not connect to GitHub, so branches not already fetched into the clone remain unknown.

No application source files were modified. This report is the only new file.

## Git evidence

Commands inspected status, local and remote-tracking refs, merge bases, commit history, and file changes.

Observed refs:

| Ref | Commit | Result |
|---|---|---|
| `assets/model` | `c7073e8` | current branch |
| `main` | `c7073e8` | tracks `origin/main` |
| `backup/before-mcp-refactor` | `c7073e8` | identical backup |
| `origin/main` | `c7073e8` | fetched remote-tracking ref |
| `origin/HEAD` | `c7073e8` | points to `origin/main` |

`git merge-base main assets/model` is `c7073e8`; `git rev-list --left-right --count main...assets/model` is `0 0`. The visible commits are:

- `d459c4d`: backend scaffolding with initial version 0.1.0.
- `c7073e8`: documentation, specifications, plans, and architecture.

`git ls-remote --heads origin` and `git remote show origin` failed with a connection error to `github.com:443`. Therefore this report cannot verify un-fetched remote branches or unpushed work. Another developer's local or unpushed changes are not represented in the repository evidence available here.

## Repository inventory and architecture

There are 76 tracked files: 42 Python files, two dependency manifests (`product_backend/pyproject.toml` and `product_backend/uv.lock`), and no frontend package manifest or tracked 3D asset. No tracked `.blend`, `.glb`, `.gltf`, `.fbx`, `.obj`, or `.ply` files were found.

The documentation layer is the most complete part of the repository:

- [SPEC.md](../../SPEC.md) defines internal-pilot scope, requirements, decisions, assumptions, and open gates.
- [ARCHITECTURE.md](../../ARCHITECTURE.md) proposes a browser editor, Django API, PostgreSQL, Redis/Celery, isolated CUDA worker, CPU export worker, and private object storage. It names `frontend/` and `ai_worker/` as proposed directories.
- [docs/API.md](../API.md) defines REST paths and Manifest v1.
- [docs/DATABASE.md](../DATABASE.md) defines the proposed relational entities and artifact lifecycle.
- [docs/BUSINESS-LOGIC.md](../BUSINESS-LOGIC.md), [docs/SECURITY.md](../SECURITY.md), and the files under [specs/](../../specs/) define state, access, provider, scene, and export rules.
- [plans/TASKS.md](../../plans/TASKS.md) and [plans/TEST-PLAN.md](../../plans/TEST-PLAN.md) are future delivery plans, not evidence of implemented features.

The implementation layer is currently only the `product_backend/` scaffold. There are no project, upload, job, scene, asset, export, serializer, view, or domain-service modules.

## Runtime entry points and imports

- [product_backend/manage.py](../../product_backend/manage.py): Django management entry point using `product_backend.settings.settings`.
- [product_backend/product_backend/wsgi.py](../../product_backend/product_backend/wsgi.py): production WSGI entry point using `product_backend.settings.production`.
- [product_backend/product_backend/asgi.py](../../product_backend/product_backend/asgi.py): production ASGI entry point using the same production settings.
- [product_backend/entrypoint.py](../../product_backend/entrypoint.py): launches Gunicorn against `product_backend.wsgi:application`.
- [product_backend/product_backend/urls.py](../../product_backend/product_backend/urls.py): currently exposes only `/admin/` and `/health/`, plus optional debug-toolbar URLs.
- [product_backend/product_backend/celery.py](../../product_backend/product_backend/celery.py): configures Celery from Django settings and autodiscovers tasks.
- [product_backend/product_backend/tasks.py](../../product_backend/product_backend/tasks.py): contains example `add`, `multiply`, and retry-demo tasks only.

Reusable backend components are the custom `users.User` model and migration, environment loader in `utils/configs_loader.py`, DRF helpers under `utils/drf_helper/`, health-check integration, layered settings, Dockerfile, compose file, CI workflow, and scaffold tests. They are foundations, not product implementations.

The documented cross-runtime scene contract is Manifest v1 in [docs/API.md](../API.md): stable object UUIDs, asset references, Y-up, nominal metres, radians in XYZ order, finite vectors, and positive scale. The docs require separate room-shell and furniture outputs, validated GLBs, immutable revisions, and revision-pinned export.

## Exact and semantic duplicates

No duplicate non-empty tracked files were found by SHA-256. The only exact matches are empty Python package-marker `__init__.py` files under settings, tests, users, and utils.

No duplicate frontend or modeling implementation exists because those implementations are absent. The layered settings files (`base.py`, `settings.py`, `production.py`, and `test.py`) have overlapping configuration by design and should not be treated as duplicate applications. `test_simple.py` and `test_health.py` both test scaffold behavior but cover different paths.

## Legacy files and unused or placeholder dependencies

The following are scaffold or example material and should be reviewed before production implementation:

- [product_backend/product_backend/tasks.py](../../product_backend/product_backend/tasks.py): demo arithmetic and error-handler tasks.
- Celery example routes, annotations, and beat schedules in [product_backend/product_backend/settings/settings.py](../../product_backend/product_backend/settings/settings.py), including `your_app.tasks.*` and example periodic jobs.
- [product_backend/tests/test_simple.py](../../product_backend/tests/test_simple.py) and other scaffold tests: useful as baseline checks, but not product acceptance coverage.
- `django-debug-toolbar`, `django-extensions`, IPython, coverage, djLint, and test/type tooling are development dependencies. They are not evidence of product features; retain only while their development use is intentional.
- `django-health-check`, Celery, Redis, PostgreSQL, DRF, and WhiteNoise are wired into the scaffold, but most product use is still planned rather than implemented.
- `product_backend/README.md` contains scaffold setup instructions and a version badge that says Django 5.2+, while `pyproject.toml` allows Django 6.1.x and the user migration was generated by Django 5.2.19. This version history should be reconciled before dependency changes.

No dependency can be conclusively declared unused solely from static inspection; the product modules that would consume them do not exist yet. The demo Celery tasks and schedules are the clearest unused application behavior.

## Conflict and ownership analysis

No current source conflict is visible. All fetched branches share one tip, and the working tree has no changes. The repository cannot show another developer's unpushed work or unfetched branch because the remote query failed. Before implementation, both developers should publish or otherwise compare branch tips and agree on ownership of the shared scene contract, Blender/MCP workflow, backend API, and frontend integration.

The highest collision risk is adding parallel contracts or parallel top-level runtimes: a Blender/MCP developer could define object IDs, axes, units, and GLB naming independently of the API/frontend developer. The manifest, GLB validation rules, and fixture set should be treated as shared interfaces before either implementation proceeds.

## Classification

| Classification | Current files or areas | Reason |
|---|---|---|
| KEEP | Root requirements, architecture, API, security, database, glossary, specs, plans; `users.User` and migration; settings and deployment scaffold | Approved scope and reusable foundation. |
| MERGE | None identified | No duplicate non-empty implementation exists. |
| REFACTOR | `product_backend` layout, settings boundaries, DRF helpers, task wiring | Needed when domain services and product APIs are introduced. |
| REPLACE | Demo tasks and example Celery routes/schedules | Replace with durable reconstruction, export, and reconciliation jobs. |
| DELETE | None approved by this audit | No source deletion is authorized. |
| REVIEW | Version metadata, CI branch triggers, scaffold tests, dependency list, Docker/compose files, and Blender/MCP handoff | Requires owner decision and compatibility evidence. |

## Proposed target structure

```text
docs/                 requirements, decisions, API, security, migration audits
contracts/            versioned scene manifest, Blender handoff, GLB validation
product_backend/      Django API, domain services, persistence, job coordination
frontend/             existing web editor and typed scene client
ai_worker/            isolated CUDA/CPU processing and GLB normalization
blender/              Blender MCP workflows, prompts, exporters, validation scripts
fixtures/             non-private rooms, objects, manifests, and round-trip GLBs
plans/                delivery tasks, test evidence, rollout and ownership
```

Keep Blender/MCP and CUDA dependencies outside the Django runtime. If MCP workflows are managed externally, `blender/` can contain only versioned contracts and runbooks rather than provider code.

## Migration plan and responsibilities

1. Reconcile branch visibility and record both developers' actual branch/worktree tips.
2. Jointly approve Manifest v1 operational details: Blender-to-web axis conversion, units, stable IDs, node naming, material/texture policy, room-shell versus furniture packaging, and validation limits.
3. Create non-private room and furniture fixtures and prove Blender export to browser loader round trips before connecting inference.
4. Blender/MCP owner: version reusable modeling workflows, exporter/handoff metadata, GLB normalization, and fixture evidence under `blender/`, `contracts/`, and `fixtures/`.
5. Backend owner: implement project/upload/job/scene/revision/export persistence and APIs using the existing Django identity, storage scope, outbox, lease, and authorization rules.
6. Frontend owner: implement the typed manifest client, editor controls, revision conflict handling, and GLB viewer/export round trips under `frontend/`.
7. Jointly integrate worker publication and API contracts, then remove or replace demo Celery behavior only after the real job boundary is tested.
8. Reconcile dependency versions, CI branch triggers, deployment settings, and documentation before pilot activation.

## Approval boundary

This audit stops before implementation. No source file was modified, moved, deleted, committed, merged, rebased, or pushed. Approval is required before adding the proposed structure or implementing Blender MCP, frontend, backend, or worker code.
