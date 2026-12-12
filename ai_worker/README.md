# Isolated AI and asset worker

This directory is reserved for the CUDA and CPU runtimes described in [../ARCHITECTURE.md](../ARCHITECTURE.md).

The worker must remain independent of Django ORM models and web-only dependencies. It exchanges durable job and artifact records through the documented API and storage boundaries, and it emits versioned, validated GLBs and scene data conforming to [../contracts/README.md](../contracts/README.md).

Do not place worker dependencies in `product_backend/pyproject.toml` unless an approved runtime-boundary decision changes. Keep model revisions, provider adapters, compatibility metadata, and validation rules explicit when implementation begins.
