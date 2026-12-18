"use client";

import { Canvas, ThreeEvent, useThree } from "@react-three/fiber";
import { Component, Suspense, useEffect, useMemo, useRef, useState } from "react";
import { DoubleSide, Plane, Raycaster, Vector2, Vector3 } from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { useLoader } from "@react-three/fiber";
import { RoomGeometry, type RoomOpening } from "./room-geometry";

export type Vec = [number, number, number];
export type Item = { id: string; name: string; category: string; product_variant_id: string; asset_id: string; transform: { position: Vec; rotation: Vec; scale: Vec } };
export type Product = { demo_price?: { amount: string; currency: string } | null; id: string; asset_id: string; name: string; category: string; dimensions: { width: number; depth: number; height: number }; sources: { seller: string; product_url: string | null; shop_contact: string | null }[] };
const NO_POINTS: number[][] = [];
export type Asset = { url: string; expires_at: string };
export type Scene = { manifest: { scene_id: string; revision: number; scale_calibrated: boolean; room: { shape?: string; footprint?: number[][]; height?: number; openings?: RoomOpening[]; source: string; result_kind?: string; background_asset_id?: string }; objects: Item[] }; asset_urls: Record<string, Asset> };

export class ModelError extends Component<{ children: React.ReactNode; name: string; onError: () => void }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  componentDidCatch() { this.props.onError(); }
  render() { return this.state.failed ? <mesh><boxGeometry args={[0.4, 0.4, 0.4]} /><meshStandardMaterial color="#c27459" /></mesh> : this.props.children; }
}
export function Model({ url }: { url: string }) {
  const gltf = useLoader(GLTFLoader, url);
  const object = useMemo(() => gltf.scene.clone(true), [gltf]);
  return <primitive object={object} />;
}
function setControlsEnabled(controls: OrbitControls, enabled: boolean) { controls.enabled = enabled; }
export function isExpiring(asset: Asset) { return Date.parse(asset.expires_at) <= Date.now() + 30000; }
export function Controls({ center, view, viewVersion, enabled, extent }: { center: Vec; view: string; viewVersion: number; enabled: boolean; extent: number }) {
  const { camera, gl } = useThree();
  const controls = useMemo(() => new OrbitControls(camera, gl.domElement), [camera, gl]);
  useEffect(() => { controls.target.set(...center); controls.update(); return () => controls.dispose(); }, [controls, center]);
  useEffect(() => { setControlsEnabled(controls, enabled); }, [controls, enabled]);
  useEffect(() => { const d = view === "fit" ? Math.max(5, extent * 1.8) : Math.max(5, camera.position.distanceTo(controls.target)); if (view === "top") camera.position.set(center[0], center[1] + d, center[2] + 0.01); else if (view === "front") camera.position.set(center[0], center[1] + 1, center[2] + d); else camera.position.set(center[0] + d * .65, center[1] + d * .65, center[2] + d * .65); camera.lookAt(...center); controls.update(); }, [view, viewVersion, extent, camera, controls, center]);
  return null;
}
export function CatalogDrop({ onDrop }: { onDrop: (id: string, position: Vec) => void }) {
  const { camera, gl } = useThree();
  useEffect(() => {
    const canvas = gl.domElement;
    const dragover = (event: DragEvent) => { if (event.dataTransfer?.types.includes("application/x-roomspace-product")) event.preventDefault(); };
    const drop = (event: DragEvent) => {
      const id = event.dataTransfer?.getData("application/x-roomspace-product");
      if (!id) return;
      event.preventDefault();
      const rect = canvas.getBoundingClientRect();
      const pointer = new Vector2((event.clientX - rect.left) / rect.width * 2 - 1, -(event.clientY - rect.top) / rect.height * 2 + 1);
      const raycaster = new Raycaster(); raycaster.setFromCamera(pointer, camera);
      const point = new Vector3();
      if (raycaster.ray.intersectPlane(new Plane(new Vector3(0, 1, 0), 0), point)) onDrop(id, [point.x, 0, point.z]);
    };
    canvas.addEventListener("dragover", dragover); canvas.addEventListener("drop", drop);
    return () => { canvas.removeEventListener("dragover", dragover); canvas.removeEventListener("drop", drop); };
  }, [camera, gl, onDrop]);
  return null;
}
export function Furniture({ item, url, mode, selected, onSelect, onStart, onMove, onEnd, onError }: { item: Item; url?: string; mode: string; selected: boolean; onSelect: () => void; onStart: () => void; onMove: (position: Vec) => void; onEnd: () => void; onError: () => void }) {
  const dragging = useRef(false);
  const plane = useMemo(() => new Plane(new Vector3(0,1,0), -item.transform.position[1]), [item.transform.position]);
  const offset = useRef(new Vector3());
  function down(e: ThreeEvent<PointerEvent>) { e.stopPropagation(); onSelect(); if (mode !== "move") return; const p = new Vector3(); if (!e.ray.intersectPlane(plane,p)) return; offset.current.set(item.transform.position[0]-p.x,0,item.transform.position[2]-p.z); dragging.current = true; (e.target as Element).setPointerCapture(e.pointerId); onStart(); }
  function move(e: ThreeEvent<PointerEvent>) { if (!dragging.current) return; e.stopPropagation(); const p = new Vector3(); if (e.ray.intersectPlane(plane,p)) onMove([p.x+offset.current.x,item.transform.position[1],p.z+offset.current.z]); }
  function up(e: ThreeEvent<PointerEvent>) { if (!dragging.current) return; e.stopPropagation(); dragging.current=false; (e.target as Element).releasePointerCapture(e.pointerId); onEnd(); }
  return <group position={item.transform.position} rotation={item.transform.rotation} scale={item.transform.scale} onPointerDown={down} onPointerMove={move} onPointerUp={up}>{url && <ModelError key={url} name={item.name} onError={onError}><Suspense fallback={null}><Model url={url} /></Suspense></ModelError>}{selected && <mesh position={[0,.02,0]} rotation={[-Math.PI/2,0,0]}><ringGeometry args={[.22,.25,32]} /><meshBasicMaterial color="#b4532a" side={DoubleSide} /></mesh>}</group>;
}
export function SharedRoom({ scene }: { scene: Omit<Scene, "manifest"> & { manifest: Omit<Scene["manifest"], "scene_id"> } }) {
  const [failed, setFailed] = useState(false);
  const { room, objects } = scene.manifest;
  const points = room.footprint ?? NO_POINTS;
  const extent = points.length ? Math.max(4, ...points.flat().map(Math.abs)) : 5;
  const center = useMemo<Vec>(() => points.length ? [
    (Math.min(...points.map(p => p[0])) + Math.max(...points.map(p => p[0]))) / 2,
    0,
    (Math.min(...points.map(p => p[1])) + Math.max(...points.map(p => p[1]))) / 2,
  ] : [0, 0, 0], [points]);
  const shell = room.background_asset_id && scene.asset_urls[room.background_asset_id]?.url;
  return <>
    {failed && <p role="alert">โหลดโมเดลบางชิ้นไม่ได้ กรุณาลองเปิดลิงก์อีกครั้ง</p>}
    <div className="editor-canvas" aria-label="ห้อง 3 มิติแบบดูอย่างเดียว">
      <Canvas camera={{ position: [extent, extent, extent * 1.3], fov: 45 }}>
        <ambientLight intensity={2} /><directionalLight position={[4, 8, 5]} intensity={2} />
        <Controls center={center} view="iso" viewVersion={0} extent={extent} enabled />
        {points.length > 0 && <RoomGeometry points={points} height={room.height ?? 2.7} openings={room.openings} />}
        {shell && <ModelError name="room" onError={() => setFailed(true)}><Suspense fallback={null}><Model url={shell} /></Suspense></ModelError>}
        {objects.map(item => {
          const url = scene.asset_urls[item.asset_id]?.url;
          return url && <group key={item.id} {...item.transform}>
            <ModelError name={item.name} onError={() => setFailed(true)}><Suspense fallback={null}><Model url={url} /></Suspense></ModelError>
          </group>;
        })}
      </Canvas>
    </div>
  </>;
}
