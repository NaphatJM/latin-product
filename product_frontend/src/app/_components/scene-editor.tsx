"use client";

import { Canvas, ThreeEvent, useThree } from "@react-three/fiber";
import { Component, Suspense, useEffect, useMemo, useRef, useState } from "react";
import { DoubleSide, Plane, Raycaster, Vector2, Vector3 } from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { useLoader } from "@react-three/fiber";
import { apiRequest, ApiError } from "@/lib/api";
import { RoomGeometry, type RoomOpening } from "./room-geometry";

type Vec = [number, number, number];
type Item = { id: string; name: string; category: string; product_variant_id: string; asset_id: string; transform: { position: Vec; rotation: Vec; scale: Vec } };
type Product = { demo_price?: { amount: string; currency: string } | null; id: string; asset_id: string; name: string; category: string; dimensions: { width: number; depth: number; height: number }; sources: { seller: string; product_url: string | null; shop_contact: string | null }[] };
const NO_POINTS: number[][] = [];
type Asset = { url: string; expires_at: string };
export type Scene = { manifest: { scene_id: string; revision: number; scale_calibrated: boolean; room: { shape?: string; footprint?: number[][]; height?: number; openings?: RoomOpening[]; source: string; result_kind?: string; background_asset_id?: string }; objects: Item[] }; asset_urls: Record<string, Asset> };

class ModelError extends Component<{ children: React.ReactNode; name: string; onError: () => void }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  componentDidCatch() { this.props.onError(); }
  render() { return this.state.failed ? <mesh><boxGeometry args={[0.4, 0.4, 0.4]} /><meshStandardMaterial color="#c27459" /></mesh> : this.props.children; }
}
function Model({ url }: { url: string }) {
  const gltf = useLoader(GLTFLoader, url);
  const object = useMemo(() => gltf.scene.clone(true), [gltf]);
  return <primitive object={object} />;
}
function setControlsEnabled(controls: OrbitControls, enabled: boolean) { controls.enabled = enabled; }
function isExpiring(asset: Asset) { return Date.parse(asset.expires_at) <= Date.now() + 30000; }
function Controls({ center, view, viewVersion, enabled, extent }: { center: Vec; view: string; viewVersion: number; enabled: boolean; extent: number }) {
  const { camera, gl } = useThree();
  const controls = useMemo(() => new OrbitControls(camera, gl.domElement), [camera, gl]);
  useEffect(() => { controls.target.set(...center); controls.update(); return () => controls.dispose(); }, [controls, center]);
  useEffect(() => { setControlsEnabled(controls, enabled); }, [controls, enabled]);
  useEffect(() => { const d = view === "fit" ? Math.max(5, extent * 1.8) : Math.max(5, camera.position.distanceTo(controls.target)); if (view === "top") camera.position.set(center[0], center[1] + d, center[2] + 0.01); else if (view === "front") camera.position.set(center[0], center[1] + 1, center[2] + d); else camera.position.set(center[0] + d * .65, center[1] + d * .65, center[2] + d * .65); camera.lookAt(...center); controls.update(); }, [view, viewVersion, extent, camera, controls, center]);
  return null;
}
function CatalogDrop({ onDrop }: { onDrop: (id: string, position: Vec) => void }) {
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
function Furniture({ item, url, mode, selected, onSelect, onStart, onMove, onEnd, onError }: { item: Item; url?: string; mode: string; selected: boolean; onSelect: () => void; onStart: () => void; onMove: (position: Vec) => void; onEnd: () => void; onError: () => void }) {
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

export function Editor({ scene, products, onDirtyChange }: { scene: Scene; products: Product[]; onDirtyChange?: (dirty: boolean) => void }) {
  const [items,setItems]=useState(scene.manifest.objects); const [revision,setRevision]=useState(scene.manifest.revision); const [urls,setUrls]=useState(scene.asset_urls ?? {}); const [selected,setSelected]=useState(""); const [message,setMessage]=useState(""); const [saving,setSaving]=useState(false); const [filter,setFilter]=useState(""); const [mode,setMode]=useState("orbit"); const [view,setView]=useState("iso"); const [dragging,setDragging]=useState(false); const [history,setHistory]=useState<Item[][]>([]); const [future,setFuture]=useState<Item[][]>([]);
  const itemsRef = useRef(items);
  const savingRef = useRef(false);
  const [savedSnapshot, setSavedSnapshot] = useState(() => JSON.stringify(scene.manifest.objects));
  const [conflict, setConflict] = useState(false);
  const [recovering, setRecovering] = useState(false);
  const [pendingAdds, setPendingAdds] = useState(0);
  const [renewAttempt, setRenewAttempt] = useState(0);
  const [grid, setGrid] = useState(true);
  const [viewVersion, setViewVersion] = useState(0);
  const dirty = JSON.stringify(items) !== savedSnapshot || pendingAdds > 0;
  useEffect(() => { onDirtyChange?.(dirty); }, [dirty, onDirtyChange]);
  useEffect(() => {
    if (!dirty) return;
    const preventClose = (event: BeforeUnloadEvent) => { event.preventDefault(); };
    window.addEventListener("beforeunload", preventClose);
    return () => window.removeEventListener("beforeunload", preventClose);
  }, [dirty]);
  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      const target = event.target;
      if (target instanceof HTMLElement && (target.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName))) return;
      if (event.key === "Escape") { setSelected(""); return; }
      if (!(event.ctrlKey || event.metaKey) || event.altKey) return;
      const key = event.key.toLowerCase();
      if (key === "z" && !event.shiftKey && history.length) {
        event.preventDefault(); setFuture([itemsRef.current, ...future]); replaceItems(history[history.length - 1]); setHistory(history.slice(0, -1));
      } else if ((key === "y" || (key === "z" && event.shiftKey)) && future.length) {
        event.preventDefault(); setHistory([...history, itemsRef.current]); replaceItems(future[0]); setFuture(future.slice(1));
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [history, future]);
  const points=scene.manifest.room.footprint ?? NO_POINTS; const bounds=points.length ? Math.max(...points.flat().map(Math.abs),4) : 5; const center=useMemo<Vec>(()=> points.length ? [(Math.max(...points.map(p=>p[0]))+Math.min(...points.map(p=>p[0])))/2,0,(Math.max(...points.map(p=>p[1]))+Math.min(...points.map(p=>p[1])))/2] : [0,0,0], [points]); const current=items.find(i=>i.id===selected);
  useEffect(() => {
    const entries = Object.entries(urls);
    if (!entries.length) return;
    const next = Math.min(...entries.map(([, asset]) => Date.parse(asset.expires_at) - Date.now() - 30000));
    let cancelled = false;
    const timer = setTimeout(() => {
      void Promise.allSettled(entries.filter(([, asset]) => isExpiring(asset)).map(async ([id]) => [id, await apiRequest<Asset>(`/assets/${id}/download/`)] as const))
        .then(results => {
          if (cancelled) return;
          const fresh = results.flatMap(result => result.status === "fulfilled" ? [result.value] : []);
          if (fresh.length) setUrls(old => ({ ...old, ...Object.fromEntries(fresh) }));
          if (results.some(result => result.status === "rejected")) {
            setMessage("Unable to renew some model access. Retrying shortly.");
            setTimeout(() => { if (!cancelled) setRenewAttempt(value => value + 1); }, 15000);
          }
        });
    }, Math.max(1000, next));
    return () => { cancelled = true; clearTimeout(timer); };
  }, [urls, renewAttempt]);
  function replaceItems(next: Item[]) { itemsRef.current = next; setItems(next); }
  function commit(next: Item[]) { setHistory(h=>[...h.slice(-49),itemsRef.current]);setFuture([]);replaceItems(next); }
  async function add(p: Product, position: Vec = [center[0],0,center[2]]) { setPendingAdds(n => n + 1); try { let asset=urls[p.asset_id]; if(!asset || isExpiring(asset)) asset=await apiRequest<Asset>(`/assets/${p.asset_id}/download/`); setUrls(old=>({...old,[p.asset_id]:asset})); const item:Item={id:crypto.randomUUID(),name:p.name,category:p.category,product_variant_id:p.id,asset_id:p.asset_id,transform:{position,rotation:[0,0,0],scale:[1,1,1]}}; commit([...itemsRef.current,item]);setSelected(item.id);setMessage(`เพิ่ม ${p.name} แล้ว`); } catch {setMessage("โหลดโมเดลสินค้าไม่สำเร็จ กรุณาลองอีกครั้ง");} finally { setPendingAdds(n => n - 1); } }
  function update(axis:0|1|2,value:number,field:"position"|"rotation") {if(!current||!Number.isFinite(value))return;const v=[...current.transform[field]] as Vec;v[axis]=value;commit(itemsRef.current.map(i=>i.id===current.id?{...i,transform:{...i.transform,[field]:v}}:i));}
  const [share, setShare] = useState<{ token: string; view_url: string } | null>(null);
  const [sharing, setSharing] = useState(false);
  const [cartPending, setCartPending] = useState(false);

  async function publish() {
    setSharing(true);
    try {
      setShare(await apiRequest<{ token: string; view_url: string }>(`/scenes/${scene.manifest.scene_id}/shares/`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ revision, kind: "layout" }),
      }));
    } catch { setMessage("สร้างลิงก์แชร์ไม่ได้ กรุณาลองอีกครั้ง"); }
    finally { setSharing(false); }
  }

  async function revoke() {
    if (!share) return;
    setSharing(true);
    try {
      await apiRequest(`/shares/${share.token}/`, { method: "DELETE" });
      setShare(null);
    } catch { setMessage("ยกเลิกลิงก์ไม่ได้ กรุณาลองอีกครั้ง"); }
    finally { setSharing(false); }
  }

  async function setCartQuantity(product: Product) {
    const quantity = itemsRef.current.filter(item => item.product_variant_id === product.id).length;
    if (!quantity) return;
    setCartPending(true);
    try {
      await apiRequest(`/cart/items/${product.id}/`, {
        method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ quantity }),
      });
      setMessage(`อัปเดตตะกร้าจำลองแล้ว · ${product.name} ${quantity} ชิ้น`);
    } catch { setMessage("?ยกเลิกลิงก์ไม่ได้ กรุณาลองอีกครั้ง"); }
    finally { setCartPending(false); }
  }
  async function save(){if(savingRef.current || pendingAdds) return; savingRef.current=true; setSaving(true); const snapshot=itemsRef.current; try{const result=await apiRequest<Scene>(`/scenes/${scene.manifest.scene_id}/`,{method:"PATCH",headers:{"Content-Type":"application/json"},body:JSON.stringify({base_revision:revision,objects:snapshot})});setRevision(result.manifest.revision);setSavedSnapshot(JSON.stringify(snapshot));setConflict(false);setMessage(JSON.stringify(itemsRef.current) === JSON.stringify(snapshot) ? "บันทึกห้องแล้ว" : "บันทึกแล้ว แต่มีการแก้ไขใหม่ที่ยังไม่ได้บันทึก");}catch(e){const stale=e instanceof ApiError&&e.status===409;setConflict(stale);setMessage(stale?"ห้องถูกแก้ไขจากที่อื่น แบบร่างยังอยู่ เลือกวิธีกู้คืนด้านล่าง":"บันทึกไม่สำเร็จ แบบร่างของคุณยังอยู่");}finally{savingRef.current=false;setSaving(false);}}
  async function recover(reapply: boolean) {
    if (recovering || savingRef.current || pendingAdds) return;
    if (!reapply && !window.confirm("โหลดห้องล่าสุดและทิ้งแบบร่างที่ยังไม่ได้บันทึก?")) return;
    setRecovering(true);
    const previousDraft = itemsRef.current;
    try {
      const latest = await apiRequest<Scene>(`/scenes/${scene.manifest.scene_id}/`);
      if (!reapply && itemsRef.current !== previousDraft) {
        setMessage("มีการแก้ไขเพิ่มเติมระหว่างโหลด แบบร่างยังอยู่ กรุณาลองอีกครั้ง");
        return;
      }
      setRevision(latest.manifest.revision);
      setSavedSnapshot(JSON.stringify(latest.manifest.objects));
      setUrls(old => ({...old, ...latest.asset_urls}));
      if (!reapply) { replaceItems(latest.manifest.objects); setHistory([]); setFuture([]); setSelected(""); }
      setConflict(false);
      setMessage(reapply ? "โหลด revision ล่าสุดแล้ว แบบร่างของคุณยังอยู่ กดบันทึกเพื่อแทนที่รายการวัตถุล่าสุด" : "โหลดห้องล่าสุดแล้ว");
    } catch { setMessage("โหลดห้องล่าสุดไม่สำเร็จ แบบร่างของคุณยังอยู่"); }
    finally { setRecovering(false); }
  }
  return <div className="editor"><div className="editor-heading"><div><h3>จัดห้องในแบบของคุณ</h3><p>เลือกสินค้า จัดวาง แล้วบันทึกห้องของคุณ</p></div><div className="editor-actions"><button disabled={!history.length} onClick={()=>{setFuture([itemsRef.current,...future]);replaceItems(history[history.length-1]);setHistory(history.slice(0,-1));}}>↶ ย้อนกลับ</button><button disabled={!future.length} onClick={()=>{setHistory([...history,itemsRef.current]);replaceItems(future[0]);setFuture(future.slice(1));}}>↷ ทำซ้ำ</button><button className="primary" disabled={saving || recovering || pendingAdds > 0 || conflict} onClick={()=>void save()}>{saving?"กำลังบันทึก…":"บันทึกห้อง"}</button><button disabled={sharing || saving || Boolean(share)} onClick={() => void publish()}>แชร์ห้องที่บันทึก</button></div></div>
    {process.env.NEXT_PUBLIC_FURNITURE_DEMO === "true" && (
      <a href="/design-room/" target="_blank" rel="noopener">เปิดห้องตัวอย่าง 3 มิติในแท็บใหม่</a>
    )}
    {share && <div className="editor-actions"><a href={share.view_url}>เปิดลิงก์ห้องที่แชร์</a><button disabled={sharing} onClick={() => void revoke()}>ยกเลิกลิงก์</button></div>}
    <p role="status">{message}</p>{conflict && <div className="editor-actions"><button disabled={recovering || pendingAdds > 0} onClick={()=>void recover(false)}>โหลดห้องล่าสุดและทิ้งแบบร่าง</button><button disabled={recovering || pendingAdds > 0} onClick={()=>void recover(true)}>เก็บแบบร่างเพื่อบันทึกทับ</button><p>เมื่อกดบันทึก รายการวัตถุล่าสุดจะถูกแทนที่ด้วยแบบร่างนี้</p></div>}{!scene.manifest.scale_calibrated&&<p>ขนาดห้องเป็นค่าประมาณ {scene.manifest.room.result_kind==="mock"&&"· ภาพจำลอง"}</p>}<div className="editor-layout"><div><div className="editor-viewport"><div className="editor-toolbar"><button className={mode==="orbit"?"chosen":""} onClick={()=>setMode("orbit")}>หมุนมุมมอง</button><button className={mode==="move"?"chosen":""} onClick={()=>setMode("move")}>ย้ายวัตถุ</button><button onClick={()=>(setView("front"),setViewVersion(v=>v+1))}>ด้านหน้า</button><button onClick={()=>(setView("top"),setViewVersion(v=>v+1))}>ด้านบน</button><button onClick={()=>(setView("iso"),setViewVersion(v=>v+1))}>3D</button><button onClick={()=>{setView("fit");setViewVersion(v=>v+1);}}>Fit</button><button aria-pressed={grid} onClick={()=>setGrid(v=>!v)}>Grid</button></div><div className="editor-canvas"><Canvas camera={{position:[bounds*1.3,bounds*1.3,bounds*1.5],fov:45}}><CatalogDrop onDrop={(id, position)=>{const product=products.find(p=>p.id===id); if(product) void add(product, position);}}/><ambientLight intensity={2}/><directionalLight position={[4,8,5]} intensity={2}/><Controls center={center} view={view} viewVersion={viewVersion} extent={bounds} enabled={!dragging}/>{grid && <gridHelper args={[Math.max(10, bounds * 2), 20, "#b6a48e", "#d2c3b0"]} position={[center[0],0.01,center[2]]}/>}{points.length>0&&<RoomGeometry points={points} height={scene.manifest.room.height ?? 2.7} openings={scene.manifest.room.openings}/ >}{scene.manifest.room.background_asset_id && urls[scene.manifest.room.background_asset_id] && <ModelError key={urls[scene.manifest.room.background_asset_id].url} name="room" onError={()=>setMessage("Unable to load room model. Please reopen the project.")}><Suspense fallback={null}><Model url={urls[scene.manifest.room.background_asset_id].url}/></Suspense></ModelError>}{items.map(item=><Furniture key={item.id} item={item} url={urls[item.asset_id]?.url} mode={mode} selected={selected===item.id} onSelect={()=>setSelected(item.id)} onStart={()=>{setHistory(h=>[...h.slice(-49),itemsRef.current]);setFuture([]);setDragging(true);}} onMove={position=>replaceItems(itemsRef.current.map(i=>i.id===item.id?{...i,transform:{...i.transform,position}}:i))} onEnd={()=>setDragging(false)} onError={()=>setMessage("Unable to load product model. Please reopen the project.")}/>)}</Canvas></div><div className="editor-hint">{mode==="move"?"ลากสินค้าเพื่อย้ายตำแหน่ง · ใช้แผงด้านล่างเพื่อระบุตัวเลข":"ลากเพื่อหมุน · เลื่อนเพื่อซูม · คลิกเพื่อเลือก"}</div></div><label>วัตถุในห้อง <select value={selected} onChange={e=>setSelected(e.target.value)}><option value="">เลือกวัตถุ</option>{items.map(i=><option key={i.id} value={i.id}>{i.name}</option>)}</select></label>{current&&<div className="editor-controls">{([0,1,2] as const).map(axis=><label key={axis}>ตำแหน่ง {"XYZ"[axis]} (ม.)<input type="number" step="0.1" value={current.transform.position[axis]} onChange={e=>update(axis,Number(e.target.value),"position")}/></label>)}{([0,1,2] as const).map(axis=><label key={`rotation-${axis}`}>หมุน {"XYZ"[axis]} (องศา)<input type="number" step="15" value={Math.round(current.transform.rotation[axis]*180/Math.PI)} onChange={e=>update(axis,Number(e.target.value)*Math.PI/180,"rotation")}/></label>)}<button onClick={()=>{commit(itemsRef.current.filter(i=>i.id!==current.id));setSelected("");}}>นำออก</button></div>}</div><aside className="editor-catalog"><h3>เลือกสินค้า</h3><label>ค้นหาสินค้า<input value={filter} onChange={e=>setFilter(e.target.value)} placeholder="ชื่อหรือประเภทสินค้า"/></label>{products.filter(p=>`${p.name} ${p.category}`.toLowerCase().includes(filter.toLowerCase())).map(p=><article key={p.id} draggable onDragStart={e=>{e.dataTransfer.setData("application/x-roomspace-product", p.id); e.dataTransfer.effectAllowed="copy";}}><strong>{p.name}</strong><small>{p.dimensions.width} × {p.dimensions.depth} × {p.dimensions.height} ม.</small><small>{p.sources.map(s=>s.seller).join(", ")}</small><button onClick={()=>void add(p)}>＋ เพิ่มในห้อง</button>{p.demo_price && items.some(item => item.product_variant_id === p.id) && <button disabled={cartPending} onClick={() => void setCartQuantity(p)}>ใช้จำนวนในห้องกับตะกร้าจำลอง</button>}</article>)}{!products.length&&<p>ยังไม่มีสินค้าในแค็ตตาล็อก</p>}</aside></div></div>;
}
