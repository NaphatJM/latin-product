# MCP integration decisions and readiness

This record applies to the shared foundation branch. It preserves the existing Django/API architecture and prepares a separate Blender MCP runtime.

## Approved decisions

- Codex orchestrates the seven custom agents.
- Blender MCP is the primary modeling interface.
- Blueprint and Web Manifest v1 remain separate versioned contracts.
- Blueprint authoring uses Blender Z-up relative coordinates.
- The web contract remains Manifest v1 with glTF Y-up, nominal metres, stable UUIDs, and position/rotation/scale vectors.
- Stable object UUIDs and asset_id metadata identify editable roots.
- room.glb is the canonical full-scene artifact; standalone furniture GLBs are optional.
- Exact real-world measurements and 3D-RE-GEN are out of scope.

## Integration boundaries

- Root AGENTS.md and README.md are preserved.
- Blender-specific instructions live under blender/AGENTS.md.
- Custom agents live under .codex/agents/.
- Blueprint schema and conversion rules live under contracts/.
- Blender scripts live under blender/scripts/.
- Synthetic fixtures live under fixtures/synthetic/.
- Django dependencies remain isolated from Blender/CUDA dependencies.

## Current readiness

| Check | State | Evidence |
|---|---|---|
| Starter-kit archive reviewed | PASS | 18 entries read from an isolated extraction |
| Archive path safety | PASS | No traversal, absolute, or symlink entries |
| Shared Blueprint schema | PASS | contracts/blueprint.schema.json |
| Blueprint conversion specification | PASS | contracts/BLUEPRINT-TO-MANIFEST.md |
| Synthetic contract fixture | PASS | fixtures/synthetic/ |
| Codex CLI | PASS | codex-cli 0.165.0 detected |
| Custom-agent loading | NOT TESTED | Requires Codex project configuration verification |
| Blender executable | BLOCKED | Not found on PATH |
| Blender MCP server | BLOCKED | No server configured |
| Live geometry smoke test | BLOCKED | Blender unavailable |

No real reference image may be processed until all critical setup checks pass and START_MODELING is explicitly issued.
