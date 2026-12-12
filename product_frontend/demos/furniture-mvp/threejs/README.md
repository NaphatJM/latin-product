# Local Furniture Decoration MVP

Standalone vanilla Three.js prototype for decorating the reconstructed room GLB. It is intentionally isolated from Django, Blender MCP, and the production web editor.

## Run

From the repository root:

```powershell
python -m http.server 8080 --bind 127.0.0.1 --directory product_frontend/demos/furniture-mvp/threejs
```

Open `http://localhost:8080`. All runtime JavaScript, room/furniture GLBs, thumbnails, and Three.js modules are local; no CDN or API request is required. The first load reads `catalog.json` and the room asset from `assets/rooms/room.glb`.

The default local Compose stack also serves the demo at `http://localhost:3000/furniture-mvp/threejs/index.html`. The home page opens the Habitat demo.

## Assets and licensing

The room copy comes from `output/batch_20261212_01/room_02/room.glb` (the existing internal POC reconstruction). Furniture models and thumbnails are from Kenney's Furniture Kit, mirrored as self-contained GLBs by [Hidencod/tge-assets](https://github.com/Hidencod/tge-assets). Kenney's pack is CC0-1.0; attribution is not required, but catalog entries preserve the source URL and a courtesy attribution string.

Selected local files: `sofa.glb` (`loungesofa`), `chair.glb` (`chairmodernframecushion`), `table.glb` (`tablecoffee`), `bed.glb` (`beddouble`), and `cabinet.glb` (`bookcaseclosed`). Their catalog presets intentionally target all materials (`editableMaterialSlots: ["all"]`) because the downloaded assets expose simple embedded materials; presets are fixed UI colors rather than product-specific dimensions.

## MVP behavior

Add independent instances, select by raycast, move/rotate with TransformControls, recolor cloned materials, resize while recontacting the floor, remove, save to localStorage, and import/export layout JSON. The model dimensions are not fabricated or presented as purchase data.

## Known limitations

This is a lightweight prototype. It does not perform collision detection, semantic room-surface placement, undo/redo, server persistence, or production asset validation. The Kenney models are stylized low-poly assets and may not visually match the reconstructed room's furniture.
