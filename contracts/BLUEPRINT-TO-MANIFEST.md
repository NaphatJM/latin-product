# Blueprint to Manifest v1

This document defines the conversion boundary between the internal Blender modeling plan and the existing web API contract. It does not change the API contract in docs/API.md.

## Versioned inputs and outputs

- blueprint.json uses contracts/blueprint.schema.json, schema_version 1, and Blender Z-up relative coordinates.
- scene.json is the Web Manifest v1 representation: Y-up, nominal metres, stable UUIDs, XYZ radians, and positive scale vectors.
- room.blend is the editable Blender authoring source.
- room.glb is the canonical full-scene export.
- qa.json records visual and structural inspection.
- validation_report.json records machine validation and explicitly distinguishes checks that were not run.

## Identity

Every modeled root has a stable `object_id` UUID and a lowercase local `asset_id` key. The orchestrator assigns and persists the object UUID in the blueprint before geometry work. The adapter carries it into Web Manifest `objects[].id` and GLB node extras. Renaming a node does not change either modeling identity.

The API's Manifest v1 `objects[].asset_id` and `room.background_asset_id` refer to scoped **Asset record UUIDs** (`docs/API.md`, `docs/DATABASE.md`), not the local modeling key. The conversion caller supplies an explicit mapping from each local `asset_id` to its Asset UUID; the adapter rejects a missing or invalid mapping. GLB extras retain the local key for node matching. Several editable roots may refer to the same canonical full-scene GLB asset for an internal POC, but backend publication requires real scoped validated Asset records and the approved object-asset policy. A locally assigned placeholder UUID is not a backend Asset record.

If an older blueprint lacks object_id, the adapter may assign a UUID once from a run namespace and the stable asset_id, then persist it into the blueprint and conversion output. It must never generate a new UUID on each export.

## Coordinate and transform rules

Blender authoring uses a right-handed Z-up basis. glTF uses a right-handed Y-up basis. Conceptually, the basis mapping is (x, y, z)_gltf = (x, z, -y)_blender, with rotations transformed by R_gltf = C R_blender C^-1 and scale components mapped through the same basis.

The Blender glTF exporter is the single conversion authority. When export_yup=True is enabled, the adapter MUST NOT apply this basis conversion manually before export. Instead:

1. Keep blueprint and Blender transforms in Blender coordinates.
2. Export the selected scene with the exporter’s Y-up conversion enabled.
3. Read the exported GLB node transforms and extras.
4. Generate scene.json from those exported nodes and the supplied Asset UUID mapping.
5. Validate a synthetic axis-marker fixture to detect double conversion.

This makes the manifest agree with the artifact the browser actually loads. The adapter must document whether each transform is local-to-root or world-space; Web Manifest v1 stores the editable root transform in the scene coordinate system, while child mesh transforms remain inside the GLB hierarchy.

## Hierarchy and editability

- room.glb contains the room shell and all furniture in one scene.
- Each editable furniture item has one top-level root node with asset_id, object_id, category, and editable: true in extras.
- Furniture mesh parts are descendants of their root.
- An editable root cannot be nested below another editable root.
- Room-shell components use separate roots and remain distinct from furniture roots.
- Node names are readable diagnostics; IDs in extras are authoritative.
- Standalone furniture GLBs are optional and are not required for the first proof of concept.

## Validation requirements

The conversion is valid only when:

- every required blueprint object has one matching manifest object;
- every manifest object maps to exactly one GLB editable root;
- IDs are unique and stable;
- all vectors are finite and have length three;
- scale components are positive;
- the GLB is Y-up after export;
- no external texture or buffer URI violates the approved storage policy;
- the manifest transforms match the exported root transforms;
- Manifest asset references are UUIDs mapped to validated, properly scoped Asset records before Web API publication;
- QA and validation status are recorded without claiming unrun checks passed.

