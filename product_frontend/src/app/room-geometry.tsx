"use client";

import { useMemo } from "react";
import { DoubleSide, Shape } from "three";

/** Scene v1 openings are measured from the start vertex of their wall, in metres. */
export type RoomOpening = {
  wall: number;
  type: "door" | "window";
  offset: number;
  width: number;
  height: number;
  sill: number;
};

type WallSegment = { start: number; end: number; bottom: number; top: number };

/** Partition a wall into rectangles around its openings, including edge-touching doors. */
export function wallSegments(length: number, height: number, openings: RoomOpening[]): WallSegment[] {
  const edges = [...new Set([0, length, ...openings.flatMap(opening => [
    Math.max(0, Math.min(length, opening.offset)),
    Math.max(0, Math.min(length, opening.offset + opening.width)),
  ])])].sort((a, b) => a - b);
  const segments: WallSegment[] = [];
  for (let i = 0; i < edges.length - 1; i++) {
    const start = edges[i], end = edges[i + 1];
    if (end <= start) continue;
    const middle = (start + end) / 2;
    const gaps = openings
      .filter(opening => opening.offset < middle && opening.offset + opening.width > middle)
      .map(opening => ({ bottom: Math.max(0, opening.sill), top: Math.min(height, opening.sill + opening.height) }))
      .filter(gap => gap.top > gap.bottom)
      .sort((a, b) => a.bottom - b.bottom);
    let bottom = 0;
    for (const gap of gaps) {
      if (gap.bottom > bottom) segments.push({ start, end, bottom, top: gap.bottom });
      bottom = Math.max(bottom, gap.top);
    }
    if (bottom < height) segments.push({ start, end, bottom, top: height });
  }
  return segments;
}

export function RoomGeometry({ points, height, openings = [] }: { points: number[][]; height: number; openings?: RoomOpening[] }) {
  const floor = useMemo(() => {
    const shape = new Shape();
    points.forEach(([x, z], i) => i ? shape.lineTo(x, -z) : shape.moveTo(x, -z));
    shape.closePath();
    return shape;
  }, [points]);

  return <group>
    <mesh rotation={[-Math.PI / 2, 0, 0]}>
      <shapeGeometry args={[floor]} />
      <meshStandardMaterial color="#e3d3c1" side={DoubleSide} />
    </mesh>
    {points.map(([x, z], index) => {
      const [nextX, nextZ] = points[(index + 1) % points.length];
      const length = Math.hypot(nextX - x, nextZ - z);
      if (!length) return null;
      const angle = -Math.atan2(nextZ - z, nextX - x);
      const segments = wallSegments(length, height, openings.filter(opening => opening.wall === index));
      return <group key={index} position={[x, 0, z]} rotation={[0, angle, 0]}>
        {segments.map((segment, segmentIndex) => <mesh key={segmentIndex} position={[(segment.start + segment.end) / 2, (segment.bottom + segment.top) / 2, 0]}>
          <boxGeometry args={[segment.end - segment.start, segment.top - segment.bottom, 0.035]} />
          <meshStandardMaterial color="#f5eee4" transparent opacity={0.15} side={DoubleSide} />
        </mesh>)}
      </group>;
    })}
  </group>;
}
