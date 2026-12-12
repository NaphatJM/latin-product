# Browser editor boundary

This directory is reserved for the browser editor and its typed scene client. The editor consumes the REST contract and Manifest v1; it must not import Django ORM code, worker modules, or provider schemas.

Keep scene state, selection, undo history, and viewport state in the browser. Persist only complete validated revisions through the API, using the optimistic base-revision rule documented in [../docs/API.md](../docs/API.md) and [../specs/scene-editor.md](../specs/scene-editor.md).

When implementation starts, put browser dependencies and lockfiles here rather than in the backend project.
