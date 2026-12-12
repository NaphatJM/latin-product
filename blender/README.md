# Blender MCP workspace

This directory is reserved for repository-managed Blender MCP workflows, prompts, exporter instructions, and interoperability checks.

Blender and MCP tooling stays outside the Django runtime. Workflows must produce artifacts that conform to the shared contract in [../contracts/README.md](../contracts/README.md) and the GLB rules in [../docs/SECURITY.md](../docs/SECURITY.md).

Do not add provider credentials, private room images, or generated user artifacts here. Keep reusable modeling procedures and non-private fixtures reviewable and versioned. A workflow is ready for integration only after its output can be validated and loaded by the target web application.
