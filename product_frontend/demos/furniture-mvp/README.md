# Habitat Furniture MVP

Standalone room decoration demo with a Canvas 3D renderer. The catalog, images, and GLBs are bundled. The demo runs entirely in the browser.

## Run locally

From the repository root:

```powershell
python -m http.server 8080 --bind 127.0.0.1 --directory product_frontend/demos/furniture-mvp
```

Open http://127.0.0.1:8080/. On Windows you can also run `START_LOCALHOST.bat` from this directory. The default local Compose build serves the demo at http://localhost:3000/furniture-mvp/index.html and opens the React workspace at http://localhost:3000/design-room/ from the Hongchan home page.

Use `index.html` over HTTP to run with the bundled assets. The team's single-file `habitat-mvp.html` is also included. Serve it from the same directory for access to the room GLBs, or choose local GLBs through the page when opening it directly. The previous Three.js prototype is available at `threejs/index.html`. Each prototype keeps its own browser-local layout format.

## Assets

| Directory | Contents |
| --- | --- |
| `models/` | `simple_room.glb`, `personal_room.glb`, `template_room.glb`, three furniture models and the original demo fallback. |
| `assets/` | Product photos, template cover and illustrative store icons. |

The simple and personal slots ship with identical geometry and represent separate demo paths. The simple slot falls back to the original demo room with a visible notice if its model fails to load. Personal and template load failures preserve the current room. Product photos represent categories and store sources are illustrative. The demo has no checkout.

## Flow

- Start in Simple room; browse furniture, add furniture and choose one of three variants. Drag furniture to move; drag green ring to rotate. Cart quantities derive from the placed objects.
- Upload room photo opens a local image chooser with a preview (JPG/PNG/WebP, up to 15 MB). The Preview 3D room button loads the prebuilt personal_room.glb. **This is a simulation, not real image-to-3D generation.** The image is decoded locally, never uploaded to a remote server, and is not persisted in the layout.
- Templates contains exactly one option, Bedroom template. Use template loads template_room.glb; Start fresh reloads it.
- Switching rooms starts a new layout and clears the cart. Switching away from a room with furniture prompts for confirmation; the upload dialog explicitly warns before previewing. Failed loads preserve the previous room. Undo restores the previous room and furniture. Save / export records room_id with the furniture layout and variants. The v6 localStorage key is separate from V5.
- Display dimensions are calculated from GLB bounding boxes, not verified room measurements. Each model is translated to a consistent bottom corner and scale can be calibrated. Existing V5 cutaway and bed toggles are only available for recognized root names.

## Placement and editable furniture

The renderer estimates a rectangular placement boundary from the floor mesh or scene bounds. Placement accounts for the rotated footprint. Furniture-to-furniture collisions and irregular floor polygons are outside this demo's placement model.

The GLB loader groups movable original furniture using glTF node metadata or furniture names. Select an original item in the viewport or **In your room** to move, rotate or reset it. Original furniture stays out of the cart. Layout JSON stores original furniture transforms separately as `original_objects`. The demo does not rewrite GLBs.

Display dimensions are estimates. The Canvas renderer supports basic triangle geometry and material factors. Texture maps, compressed meshes, transparency and advanced PBR require a fuller glTF renderer.
