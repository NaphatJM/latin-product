# Shared contracts

This directory is the single source of truth for data exchanged between the Django API, browser editor, isolated workers, and Blender MCP workflows.

The initial contract is Manifest v1 in [../docs/API.md](../docs/API.md). Keep these invariants aligned across runtimes:

- Y-up coordinates and nominal metre units.
- Radians in XYZ rotation order.
- Exactly three finite numbers for position, rotation, and scale vectors.
- Positive scale components and stable object UUIDs.
- Separate room-shell and furniture asset references.
- Validated GLB references only; no provider-specific schema in browser code.

Add a versioned contract here only after updating the API and relevant specifications. Blender exporters, workers, and the frontend must consume the same versioned contract rather than defining local copies.
