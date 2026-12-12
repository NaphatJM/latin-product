import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import ts from "typescript";

// Compile the same TSX used by the editor without adding a test dependency.
// The tested geometry function is independent of React and Three.js rendering.
const source = readFileSync(new URL("../src/app/_components/room-geometry.tsx", import.meta.url), "utf8");
const compiled = ts.transpileModule(source, {
  compilerOptions: { module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.ReactJSX },
}).outputText;
const testModule = { exports: {} };
const stubs = { "react/jsx-runtime": {}, react: {}, three: {} };
const load = (name) => {
  assert.ok(Object.hasOwn(stubs, name), `Unexpected dependency: ${name}`);
  return stubs[name];
};
new Function("require", "module", "exports", compiled)(load, testModule, testModule.exports);
const { wallSegments } = testModule.exports;

function opening(offset, width, sill, height, type = "window") {
  return { wall: 0, type, offset, width, sill, height };
}

// Compare the generated rectangles to the expected solid/empty regions at a
// set of non-boundary points, so the test does not depend on the partitioning.
function assertWallMatches(length, height, openings) {
  const segments = wallSegments(length, height, openings);
  for (const segment of segments) {
    assert.ok(segment.start >= 0 && segment.end <= length && segment.start < segment.end);
    assert.ok(segment.bottom >= 0 && segment.top <= height && segment.bottom < segment.top);
  }
  for (let ix = 0; ix < 80; ix++) {
    const x = ((ix + 0.37) / 80) * length;
    for (let iy = 0; iy < 60; iy++) {
      const y = ((iy + 0.41) / 60) * height;
      const hole = openings.some((o) => x > o.offset && x < o.offset + o.width && y > o.sill && y < o.sill + o.height);
      const coverage = segments.filter((s) => x > s.start && x < s.end && y > s.bottom && y < s.top).length;
      assert.equal(coverage, hole ? 0 : 1, `Unexpected coverage at (${x}, ${y})`);
    }
  }
}

test("a wall without openings remains solid", () => {
  assertWallMatches(4, 2.8, []);
});

test("door at the floor and a raised window leave matching openings", () => {
  assertWallMatches(4, 2.8, [opening(0.5, 0.9, 0, 2.1, "door"), opening(2, 1, 1, 1)]);
});

test("openings touching the wall edges leave no sliver across the opening", () => {
  assertWallMatches(4, 3, [opening(0, 1, 0, 2, "door"), opening(3, 1, 2, 1)]);
});

test("two vertically separated openings at the same offset retain the wall between them", () => {
  assertWallMatches(4, 3, [opening(1, 1.5, 0, 1, "door"), opening(1, 1.5, 2, 1)]);
});

test("adjacent openings and an opening spanning the whole wall render correctly", () => {
  assertWallMatches(4, 3, [opening(0, 2, 0, 2, "door"), opening(2, 2, 0, 2, "door")]);
  assertWallMatches(4, 3, [opening(0, 4, 0, 3, "door")]);
});
