# Repository agent instructions

This repository defines a single-photo room reconstruction platform with a browser editor and asynchronous AI processing. These instructions apply at the repository root, including frontend and backend work. The current authorized deliverable is documentation. Start application implementation only when requested.

## Required reading before changing any feature

1. Read [README.md](README.md), [SPEC.md](SPEC.md) and the relevant feature specification under [specs/](specs/).
2. Read the corresponding sections in [ARCHITECTURE.md](ARCHITECTURE.md), [BUSINESS-LOGIC.md](docs/BUSINESS-LOGIC.md), [API.md](docs/API.md), [DATABASE.md](docs/DATABASE.md) and [SECURITY.md](docs/SECURITY.md).
3. Read the task in [TASKS.md](plans/TASKS.md), its dependencies in [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) and its cases in [TEST-PLAN.md](plans/TEST-PLAN.md).
4. Verify that decisions blocking the task are approved. Ask the project owner before changes to user access, provider disclosure, billing, scene semantics, scope, database authority or deployment boundaries. Pause the affected work when a contract conflicts or is undocumented.

## Development rules

- Keep product behavior within documented and approved scope. Use domain services for transactional rules, API serializers for boundary validation and runtime adapters for provider calls.
- Keep CUDA and research dependencies outside the Django runtime. Use the repository's Django user model via `AUTH_USER_MODEL`. Keep the browser independent of Django ORM models and provider schemas.
- Follow the backend's Ruff, mypy and pytest configuration. Use typed browser interfaces and the approved scene schema for cross-runtime contracts.
- Scope access before reading private data or issuing URLs. Keep credentials server-side and omit private media and tokens from logs. Enforce approved provider and consent rules before egress.
- Reuse existing dependencies. Record the reason, license, runtime boundary and lockfile change for an added dependency. Pin research code and model revisions used for repeatability.
- Run the mapped tests and the checks used by the affected scaffold. Include concurrent delivery or save tests for changes to job publication or revision handling. Use controlled fixtures for provider integration checks.
- Update requirement, contract, task and test references together when behavior changes. Keep confirmed decisions, design proposals, assumptions and open questions accurately labeled. See the terms in [GLOSSARY.md](docs/GLOSSARY.md).

## Directory boundaries

Root Markdown governs the product. Feature specifications live in `specs/`, shared contracts in `docs/`, delivery records in `plans/` and the existing Django scaffold in `product_backend/`. Browser and AI runtime directories are proposed in [ARCHITECTURE.md](ARCHITECTURE.md).
