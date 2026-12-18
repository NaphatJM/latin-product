"use client";

import { Canvas, useThree } from "@react-three/fiber";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { apiRequest, ApiError } from "@/lib/api";
import { baht, getBudget } from "@/lib/budget";
import { Icon, type IconName } from "./icons";
import { RoomGeometry } from "./room-geometry";
import { CatalogDrop, Controls, Furniture, isExpiring, Model, ModelError, type Asset, type Item, type Product, type Scene, type Vec } from "./scene-editor";
import { Alert, Button, Chip, IconButton } from "./ui";
import styles from "./room-editor.module.css";

type Page<T> = { items: T[]; next_cursor: string | null };
type SaveState = "saved" | "dirty" | "saving" | "offline" | "conflict";
type Toast = { tone: "info" | "danger"; title: string; body?: string; undo?: Item[] };

const NO_POINTS: number[][] = [];
const COACH_KEY = "hongchan:editor-coach-done";
const CATEGORIES: Record<string, { label: string; icon: IconName }> = {
  table: { label: "โต๊ะ", icon: "table" }, "side-table": { label: "โต๊ะข้าง", icon: "table" }, desk: { label: "โต๊ะทำงาน", icon: "table" },
  chair: { label: "เก้าอี้", icon: "chair" }, sofa: { label: "โซฟา", icon: "chair" }, bed: { label: "เตียง", icon: "bed" },
  storage: { label: "ตู้/ชั้น", icon: "cabinet" }, cabinet: { label: "ตู้/ชั้น", icon: "cabinet" }, shelf: { label: "ชั้นวาง", icon: "cabinet" },
  lamp: { label: "โคมไฟ", icon: "lamp" }, lighting: { label: "โคมไฟ", icon: "lamp" }, decor: { label: "ของแต่ง", icon: "plant" },
};
const category = (slug: string) => CATEGORIES[slug] ?? { label: slug, icon: "cube" as IconName };
const price = (product?: Product) => product?.demo_price ? Number(product.demo_price.amount) : 0;
const cm = (metres: number) => Math.round(metres * 100);
const COACH = [
  { title: "กด + เพื่อวางของลงห้อง", body: "ของจะไปอยู่ตรงกลางห้อง หรือลากการ์ดไปวางตรงที่ชอบ" },
  { title: "ลากเพื่อย้าย เลือกแล้วหมุนหรือลบได้", body: "กดของในห้องเพื่อเปิดแถบเครื่องมือ ปุ่ม R หมุน 90° ปุ่ม Delete ลบ" },
  { title: "ดูงบได้ตลอด", body: "แถบด้านล่างบอกว่าใช้ไปเท่าไรจากงบ ถ้าเกินงบจะเปลี่ยนเป็นสีแดง" },
];

async function allPages<T>(path: string) {
  const items: T[] = [];
  let cursor: string | null = null;
  do {
    const query = new URLSearchParams({ limit: "100" });
    if (cursor) query.set("cursor", cursor);
    const page: Page<T> = await apiRequest<Page<T>>(`${path}?${query}`);
    items.push(...page.items);
    cursor = page.next_cursor;
  } while (cursor);
  return items;
}

// Moves the camera towards or away from the room centre when the zoom buttons change `zoom`.
function Zoom({ zoom, center }: { zoom: { n: number; dir: number }; center: Vec }) {
  const { camera } = useThree();
  useEffect(() => {
    if (!zoom.n) return;
    const factor = zoom.dir > 0 ? 0.8 : 1.25;
    camera.position.set(
      center[0] + (camera.position.x - center[0]) * factor,
      center[1] + (camera.position.y - center[1]) * factor,
      center[2] + (camera.position.z - center[2]) * factor,
    );
  }, [zoom, center, camera]);
  return null;
}

/** Room editor from Figma H1-J12, on the backend scene API (autosave by revision, share, cart). */
export function RoomEditor({ project, scene, onExit }: { project: { id: string; name: string }; scene: Scene; onExit: () => void }) {
  const router = useRouter();
  const [items, setItems] = useState(scene.manifest.objects);
  const itemsRef = useRef(items);
  const [revision, setRevision] = useState(scene.manifest.revision);
  const revisionRef = useRef(revision);
  const [savedSnapshot, setSavedSnapshot] = useState(() => JSON.stringify(scene.manifest.objects));
  const [saveState, setSaveState] = useState<SaveState>("saved");
  const savingRef = useRef(false);
  const [urls, setUrls] = useState<Record<string, Asset>>(scene.asset_urls ?? {});
  const [history, setHistory] = useState<Item[][]>([]);
  const [future, setFuture] = useState<Item[][]>([]);
  const [pendingAdds, setPendingAdds] = useState(0);
  const [selectedId, setSelectedId] = useState("");
  const [detail, setDetail] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [view, setView] = useState({ name: "iso", version: 0 });
  const [zoom, setZoom] = useState({ n: 0, dir: 0 });
  const [products, setProducts] = useState<Product[] | null>(null);
  const [catalogFailed, setCatalogFailed] = useState(false);
  const [categoryFilter, setCategoryFilter] = useState("all");
  const [query, setQuery] = useState("");
  const [sortByPrice, setSortByPrice] = useState(false);
  const [seller, setSeller] = useState("");
  const [listView, setListView] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const [toast, setToast] = useState<Toast | null>(null);
  const [modelFailed, setModelFailed] = useState(false);
  const [help, setHelp] = useState(false);
  const [coach, setCoach] = useState(() => !window.localStorage.getItem(COACH_KEY) && !scene.manifest.objects.length ? 0 : -1);
  const [summaryBusy, setSummaryBusy] = useState(false);
  const [budget] = useState(() => getBudget(project.id));
  const shareRef = useRef<HTMLDialogElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);

  const dirty = JSON.stringify(items) !== savedSnapshot;
  const productById = useMemo(() => new Map((products ?? []).map(p => [p.id, p])), [products]);
  const total = items.reduce((sum, item) => sum + price(productById.get(item.product_variant_id)), 0);
  const over = budget !== null && total > budget;
  const selected = items.find(item => item.id === selectedId);
  const selectedProduct = selected && productById.get(selected.product_variant_id);
  const points = scene.manifest.room.footprint ?? NO_POINTS;
  const bounds = points.length ? Math.max(...points.flat().map(Math.abs), 4) : 5;
  const center = useMemo<Vec>(() => points.length ? [
    (Math.max(...points.map(p => p[0])) + Math.min(...points.map(p => p[0]))) / 2, 0,
    (Math.max(...points.map(p => p[1])) + Math.min(...points.map(p => p[1]))) / 2,
  ] : [0, 0, 0], [points]);

  useEffect(() => {
    allPages<Product>("/catalog/products/").then(setProducts).catch(() => setCatalogFailed(true));
  }, []);

  // Renew signed model URLs shortly before they expire.
  useEffect(() => {
    const entries = Object.entries(urls);
    if (!entries.length) return;
    const next = Math.min(...entries.map(([, asset]) => Date.parse(asset.expires_at) - Date.now() - 30000));
    const timer = setTimeout(() => {
      void Promise.allSettled(entries.filter(([, asset]) => isExpiring(asset)).map(async ([id]) => [id, await apiRequest<Asset>(`/assets/${id}/download/`)] as const))
        .then(results => {
          const fresh = results.flatMap(result => result.status === "fulfilled" ? [result.value] : []);
          if (fresh.length) setUrls(old => ({ ...old, ...Object.fromEntries(fresh) }));
        });
    }, Math.max(1000, next));
    return () => clearTimeout(timer);
  }, [urls]);

  function replace(next: Item[]) { itemsRef.current = next; setItems(next); }
  const commit = useCallback((next: Item[]) => { setHistory(h => [...h.slice(-49), itemsRef.current]); setFuture([]); itemsRef.current = next; setItems(next); }, []);
  const undo = useCallback(() => {
    if (!history.length) return;
    setFuture(f => [itemsRef.current, ...f]); replace(history[history.length - 1]); setHistory(h => h.slice(0, -1));
  }, [history]);
  const redo = useCallback(() => {
    if (!future.length) return;
    setHistory(h => [...h, itemsRef.current]); replace(future[0]); setFuture(f => f.slice(1));
  }, [future]);

  const save = useCallback(async () => {
    if (savingRef.current) return;
    savingRef.current = true; setSaveState("saving");
    const snapshot = itemsRef.current;
    try {
      const result = await apiRequest<Scene>(`/scenes/${scene.manifest.scene_id}/`, {
        method: "PATCH", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ base_revision: revisionRef.current, objects: snapshot }),
      });
      revisionRef.current = result.manifest.revision; setRevision(result.manifest.revision);
      setSavedSnapshot(JSON.stringify(snapshot));
      setSaveState(JSON.stringify(itemsRef.current) === JSON.stringify(snapshot) ? "saved" : "dirty");
    } catch (e) {
      setSaveState(e instanceof ApiError && e.status === 409 ? "conflict" : "offline");
    } finally { savingRef.current = false; }
  }, [scene.manifest.scene_id]);

  // Autosave a moment after the last change.
  useEffect(() => {
    if (!dirty || pendingAdds || dragging || saveState === "conflict" || saveState === "offline") return;
    const timer = setTimeout(() => void save(), 1200);
    return () => clearTimeout(timer);
  }, [items, dirty, pendingAdds, dragging, saveState, save]);
  useEffect(() => {
    if (!dirty) return;
    const keep = (event: BeforeUnloadEvent) => event.preventDefault();
    window.addEventListener("beforeunload", keep);
    return () => window.removeEventListener("beforeunload", keep);
  }, [dirty]);

  async function recover(keepDraft: boolean) {
    try {
      const latest = await apiRequest<Scene>(`/scenes/${scene.manifest.scene_id}/`);
      revisionRef.current = latest.manifest.revision; setRevision(latest.manifest.revision);
      setUrls(old => ({ ...old, ...latest.asset_urls }));
      if (keepDraft) { setSaveState("dirty"); setSavedSnapshot(JSON.stringify(latest.manifest.objects)); }
      else { replace(latest.manifest.objects); setSavedSnapshot(JSON.stringify(latest.manifest.objects)); setHistory([]); setFuture([]); setSaveState("saved"); }
    } catch { setSaveState("offline"); }
  }

  async function add(product: Product, position: Vec = center) {
    setPendingAdds(n => n + 1);
    const before = itemsRef.current;
    try {
      let asset = urls[product.asset_id];
      if (!asset || isExpiring(asset)) asset = await apiRequest<Asset>(`/assets/${product.asset_id}/download/`);
      setUrls(old => ({ ...old, [product.asset_id]: asset }));
      const item: Item = { id: crypto.randomUUID(), name: product.name, category: product.category, product_variant_id: product.id, asset_id: product.asset_id,
        transform: { position: [position[0], 0, position[2]], rotation: [0, 0, 0], scale: [1, 1, 1] } };
      commit([...itemsRef.current, item]);
      setSelectedId(item.id);
      const after = total + price(product);
      if (budget !== null && after > budget) setToast({ tone: "danger", title: `เกินงบแล้ว ${baht(after - budget)}`, body: `${product.name} เพิ่มราคา ${baht(price(product))} ลองเลือกรุ่นที่ถูกกว่า หรือขยับงบ`, undo: before });
    } catch { setToast({ tone: "danger", title: "โหลดของชิ้นนี้ไม่ได้", body: "ลองกด + อีกครั้ง" }); }
    finally { setPendingAdds(n => n - 1); }
  }
  const remove = useCallback((item: Item) => {
    const before = itemsRef.current;
    commit(itemsRef.current.filter(i => i.id !== item.id));
    setSelectedId(""); setDetail(false);
    setToast({ tone: "info", title: `ลบ${item.name}แล้ว`, undo: before });
  }, [commit]);
  const rotate = useCallback((item: Item) => {
    commit(itemsRef.current.map(i => i.id === item.id ? { ...i, transform: { ...i.transform, rotation: [i.transform.rotation[0], i.transform.rotation[1] + Math.PI / 2, i.transform.rotation[2]] } } : i));
  }, [commit]);
  function duplicate(item: Item) {
    const copy: Item = { ...item, id: crypto.randomUUID(), transform: { ...item.transform, position: [item.transform.position[0] + 0.4, item.transform.position[1], item.transform.position[2] + 0.4] } };
    commit([...itemsRef.current, copy]); setSelectedId(copy.id);
  }

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      const target = event.target;
      if (target instanceof HTMLElement && (target.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName))) return;
      const current = itemsRef.current.find(i => i.id === selectedId);
      if (event.key === "Escape") { setSelectedId(""); setDetail(false); }
      else if ((event.key === "Delete" || event.key === "Backspace") && current) { event.preventDefault(); remove(current); }
      else if (event.key.toLowerCase() === "r" && !event.ctrlKey && !event.metaKey && current) rotate(current);
      else if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "z") { event.preventDefault(); if (event.shiftKey) redo(); else undo(); }
      else if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "y") { event.preventDefault(); redo(); }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [selectedId, undo, redo, remove, rotate]);

  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => setToast(null), 8000);
    return () => clearTimeout(timer);
  }, [toast]);

  // K1: make the cart match what is in this room, then open the summary.
  async function openSummary() {
    setSummaryBusy(true);
    try {
      if (dirty) await save();
      const counts = new Map<string, number>();
      for (const item of itemsRef.current) if (productById.get(item.product_variant_id)?.demo_price) counts.set(item.product_variant_id, (counts.get(item.product_variant_id) ?? 0) + 1);
      const cart = await apiRequest<{ items: { variant_id: string }[] }>("/cart/");
      const put = (id: string, quantity: number) => apiRequest(`/cart/items/${id}/`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ quantity }) });
      for (const line of cart.items) if (!counts.has(line.variant_id)) await put(line.variant_id, 0);
      for (const [id, quantity] of counts) await put(id, quantity);
      router.push(`/cart/?project=${project.id}`);
    } catch { setToast({ tone: "danger", title: "เปิดสรุปห้องไม่ได้", body: "ลองอีกครั้ง" }); }
    finally { setSummaryBusy(false); }
  }

  function closeCoach() { window.localStorage.setItem(COACH_KEY, "1"); setCoach(-1); }

  const categories = [...new Set((products ?? []).map(p => p.category))];
  const sellers = [...new Set((products ?? []).flatMap(p => p.sources.map(s => s.seller)))];
  const counts = new Map<string, number>();
  for (const item of items) counts.set(item.product_variant_id, (counts.get(item.product_variant_id) ?? 0) + 1);
  const visible = (products ?? [])
    .filter(p => categoryFilter === "all" || p.category === categoryFilter)
    .filter(p => !seller || p.sources.some(s => s.seller === seller))
    .filter(p => `${p.name} ${category(p.category).label} ${p.sources.map(s => s.seller).join(" ")}`.toLowerCase().includes(query.trim().toLowerCase()))
    .sort((a, b) => sortByPrice ? price(a) - price(b) : 0);
  const shown = saveState === "saved" && dirty ? "dirty" : saveState;
  const status = { saved: "บันทึกแล้ว", dirty: "ยังไม่บันทึก", saving: "กำลังบันทึก…", offline: "ยังไม่ได้บันทึก (ออฟไลน์)", conflict: "มีการแก้จากที่อื่น" }[shown];

  return (
    <div className={styles.editor}>
      <header className={styles.header}>
        <div className={styles.title}>
          <IconButton icon="arrowLeft" label="กลับไปที่โปรเจกต์ของฉัน" onClick={onExit} />
          <div><h1>{project.name}</h1><span role="status">{status}</span></div>
        </div>
        <div className={styles.history}>
          <IconButton icon="undo" label="ย้อนกลับ (Ctrl+Z)" disabled={!history.length} onClick={undo} />
          <IconButton icon="redo" label="ทำซ้ำ (Ctrl+Y)" disabled={!future.length} onClick={redo} />
        </div>
        <div className={styles.actions}>
          <button className={styles.headerLink} onClick={() => setHelp(true)}><Icon name="help" size={18} />วิธีใช้</button>
          <span className={styles.cartCount}>ในห้อง {items.length}</span>
          <Button variant="secondary" size="sm" onClick={() => shareRef.current?.showModal()}><Icon name="share" size={16} />แชร์</Button>
        </div>
      </header>

      {/* M1: the editor needs a wide screen; phones get a notice instead. */}
      <section className={styles.mobileNotice} aria-label="จัดห้องบนคอมพิวเตอร์">
        <h2>จัดห้องบนคอมพิวเตอร์นะ</h2>
        <p>จัด hong ต้องใช้จอใหญ่กับเมาส์ บนมือถือเปิดดูห้องที่แชร์ไว้ได้</p>
        <Button onClick={onExit}>กลับไปที่โปรเจกต์ของฉัน</Button>
      </section>
      <div className={styles.workspace} data-collapsed={collapsed || undefined}>
        <nav className={styles.rail} aria-label="หมวดของแต่งห้อง">
          <RailItem icon="grid" label="ทั้งหมด" active={categoryFilter === "all"} onClick={() => { setCategoryFilter("all"); setCollapsed(false); }} />
          {categories.map(slug => <RailItem key={slug} icon={category(slug).icon} label={category(slug).label} active={categoryFilter === slug}
            onClick={() => { setCategoryFilter(slug); setCollapsed(false); }} />)}
        </nav>

        {!collapsed && <aside className={styles.catalog} aria-label="คลังของแต่งห้อง">
          <div className={styles.catalogHead}>
            <h2>{categoryFilter === "all" ? "ทั้งหมด" : category(categoryFilter).label}</h2>
            <div className={styles.viewToggle} role="group" aria-label="มุมมองรายการ">
              <button aria-pressed={!listView} aria-label="แบบช่อง" onClick={() => setListView(false)}><Icon name="grid" size={16} /></button>
              <button aria-pressed={listView} aria-label="แบบลิสต์" onClick={() => setListView(true)}><Icon name="list" size={16} /></button>
            </div>
            <IconButton icon="chevronLeft" label="หุบคลัง" onClick={() => setCollapsed(true)} />
          </div>
          <label className={styles.search}>
            <Icon name="search" size={18} />
            <span className={styles.srOnly}>ค้นหาเฟอร์นิเจอร์</span>
            <input value={query} onChange={event => setQuery(event.target.value)} placeholder="ค้นหาเฟอร์นิเจอร์" />
          </label>
          <div className={styles.chips}>
            <Chip selected={sortByPrice} onClick={() => setSortByPrice(v => !v)}>ราคาต่ำไปสูง</Chip>
            {sellers.map(name => <Chip key={name} selected={seller === name} onClick={() => setSeller(seller === name ? "" : name)}>{name}</Chip>)}
          </div>
          {catalogFailed && <Alert tone="danger" title="โหลดคลังของไม่ได้" action={<Button variant="secondary" size="sm" onClick={() => location.reload()}>ลองใหม่</Button>} />}
          {!products && !catalogFailed && <div className={styles.grid} aria-busy="true" aria-label="กำลังโหลดคลัง">
            {[0, 1, 2, 3].map(i => <div key={i} className={styles.skeleton} />)}
          </div>}
          {products && visible.length === 0 && <div className={styles.empty}>
            <Icon name="search" size={28} />
            <strong>ไม่เจอ{query ? ` "${query}"` : "ของในหมวดนี้"}</strong>
            <span>ลองคำอื่น หรือดูทุกหมวด</span>
            <Button variant="secondary" size="sm" onClick={() => { setQuery(""); setSeller(""); setCategoryFilter("all"); }}>ล้างการค้นหา</Button>
          </div>}
          <div className={listView ? styles.list : styles.grid}>
            {visible.map(product => {
              const inRoom = counts.get(product.id) ?? 0;
              return (
                <article key={product.id} className={styles.product} draggable
                  onDragStart={event => { event.dataTransfer.setData("application/x-roomspace-product", product.id); event.dataTransfer.effectAllowed = "copy"; }}>
                  <div className={styles.thumb} aria-hidden="true">{!listView && "รูป"}</div>
                  <div className={styles.productText}>
                    <strong>{product.name}</strong>
                    {!listView && <small>{product.sources.map(s => s.seller).join(", ")}</small>}
                    <b>{product.demo_price ? baht(price(product)) : "ไม่มีราคา"}</b>
                  </div>
                  {inRoom > 0 && <span className={styles.inRoom} title={`อยู่ในห้อง ${inRoom} ชิ้น`}><Icon name="check" size={14} />{inRoom}</span>}
                  <button className={styles.add} aria-label={`เพิ่ม ${product.name} ลงห้อง`} disabled={pendingAdds > 0} onClick={() => void add(product)}>
                    <Icon name="plus" size={listView ? 22 : 18} />
                  </button>
                </article>
              );
            })}
          </div>
          {coach >= 0 && <div className={styles.coach} role="dialog" aria-label="แนะนำการใช้งาน">
            <span>{coach + 1} / {COACH.length}</span>
            <strong>{COACH[coach].title}</strong>
            <p>{COACH[coach].body}</p>
            <div><Button variant="ghost" size="sm" onClick={closeCoach}>ข้าม</Button>
              <Button size="sm" onClick={() => coach + 1 < COACH.length ? setCoach(coach + 1) : closeCoach()}>{coach + 1 < COACH.length ? "ต่อไป" : "เริ่มจัดเลย"}</Button></div>
          </div>}
        </aside>}
        {collapsed && <IconButton className={styles.expand} icon="chevronRight" label="เปิดคลัง" onClick={() => setCollapsed(false)} />}

        <section className={styles.stage} aria-label="ห้อง 3D">
          <div className={styles.viewControl} role="group" aria-label="มุมมอง">
            {([["top", "ด้านบน"], ["iso", "3D"], ["fit", "พอดีจอ"]] as const).map(([name, label]) => (
              <button key={name} aria-pressed={view.name === name} onClick={() => setView(v => ({ name, version: v.version + 1 }))}>{label}</button>
            ))}
            <IconButton icon="zoomOut" label="ซูมออก" onClick={() => setZoom(z => ({ n: z.n + 1, dir: -1 }))} />
            <IconButton icon="zoomIn" label="ซูมเข้า" onClick={() => setZoom(z => ({ n: z.n + 1, dir: 1 }))} />
          </div>
          <div className={styles.canvas}>
            <Canvas ref={canvasRef} gl={{ preserveDrawingBuffer: true }} camera={{ position: [bounds * 1.3, bounds * 1.3, bounds * 1.5], fov: 45 }}
              onPointerMissed={() => { setSelectedId(""); setDetail(false); }}>
              <color attach="background" args={["#fdf6f1"]} />
              <CatalogDrop onDrop={(id, position) => { const product = productById.get(id); if (product) void add(product, position); }} />
              <ambientLight intensity={2} /><directionalLight position={[4, 8, 5]} intensity={2} />
              <Controls center={center} view={view.name} viewVersion={view.version} extent={bounds} enabled={!dragging} />
              <Zoom zoom={zoom} center={center} />
              {points.length > 0 && <RoomGeometry points={points} height={scene.manifest.room.height ?? 2.7} openings={scene.manifest.room.openings} />}
              {scene.manifest.room.background_asset_id && urls[scene.manifest.room.background_asset_id] && (
                <ModelError name="room" onError={() => setModelFailed(true)}>
                  <Model url={urls[scene.manifest.room.background_asset_id].url} />
                </ModelError>
              )}
              {items.map(item => <Furniture key={item.id} item={item} url={urls[item.asset_id]?.url} mode="move" selected={selectedId === item.id}
                onSelect={() => setSelectedId(item.id)}
                onStart={() => { setHistory(h => [...h.slice(-49), itemsRef.current]); setFuture([]); setDragging(true); }}
                onMove={position => replace(itemsRef.current.map(i => i.id === item.id ? { ...i, transform: { ...i.transform, position } } : i))}
                onEnd={() => setDragging(false)} onError={() => setModelFailed(true)} />)}
            </Canvas>
          </div>

          {selected && <div className={styles.toolbar} role="toolbar" aria-label={`เครื่องมือ ${selected.name}`}>
            <button onClick={() => rotate(selected)}><Icon name="rotate" size={16} />หมุน</button>
            <button onClick={() => duplicate(selected)}><Icon name="copy" size={16} />สำเนา</button>
            <button onClick={() => remove(selected)}><Icon name="trash" size={16} />ลบ</button>
            <button onClick={() => setDetail(true)}><Icon name="info" size={16} />ข้อมูล</button>
          </div>}

          <div className={styles.notices}>
            {modelFailed && <Alert tone="danger" title="โหลดโมเดล 3D บางชิ้นไม่ได้" action={<Button variant="secondary" size="sm" onClick={() => location.reload()}><Icon name="refresh" size={16} />โหลดใหม่</Button>}>ของที่จัดไว้ยังอยู่ครบ</Alert>}
            {saveState === "offline" && <Alert tone="warning" title="เน็ตหลุดอยู่" action={<Button variant="secondary" size="sm" onClick={() => void save()}><Icon name="refresh" size={16} />ลองอีกครั้ง</Button>}>จัดต่อได้ตามปกติ ที่ทำไว้จะบันทึกเมื่อกลับมาออนไลน์</Alert>}
            {saveState === "conflict" && <Alert tone="warning" title="ห้องนี้ถูกแก้จากที่อื่น" action={<span className={styles.pair}>
              <Button variant="secondary" size="sm" onClick={() => void recover(false)}>โหลดล่าสุด</Button>
              <Button size="sm" onClick={() => void recover(true)}>ใช้ของฉัน</Button></span>}>เลือกว่าจะใช้ห้องล่าสุด หรือบันทึกทับด้วยที่จัดไว้ตอนนี้</Alert>}
            {toast && <Alert tone={toast.tone === "danger" ? "danger" : "info"} title={toast.title} action={toast.undo && <Button variant="secondary" size="sm"
              onClick={() => { commit(toast.undo!); setToast(null); }}><Icon name="undo" size={16} />เลิกทำ</Button>}>{toast.body}</Alert>}
          </div>

          {items.length > 0 && <div className={styles.inRoomBar}>
            <span>ในห้องนี้</span>
            <div>{items.map(item => <Chip key={item.id} selected={item.id === selectedId} onClick={() => setSelectedId(item.id)}>{item.name}</Chip>)}</div>
          </div>}

          <div className={styles.footer}>
            <div className={styles.budget} data-over={over || undefined}>
              <span>{budget !== null ? <>ใช้ไป <b>{baht(total)}</b> จากงบ {baht(budget)}</> : <>ใช้ไป <b>{baht(total)}</b> ยังไม่ได้ตั้งงบ</>}</span>
              {budget !== null && <span className={styles.meter}><span style={{ width: `${Math.min(100, total / budget * 100)}%` }} /></span>}
            </div>
            {over && <span className={styles.overPill}><Icon name="warning" size={16} />เกินงบ {baht(total - budget!)}</span>}
            <Button className={styles.summary} disabled={summaryBusy || !items.length} onClick={() => void openSummary()}>
              {summaryBusy ? "กำลังเปิด…" : `สรุปห้องนี้ (${items.length} ชิ้น)`}
            </Button>
          </div>
        </section>

        {selected && detail && <aside className={styles.detail} aria-label="รายละเอียด">
          <div className={styles.detailHead}><h2>รายละเอียด</h2><IconButton icon="x" label="ปิดรายละเอียด" onClick={() => setDetail(false)} /></div>
          <div className={styles.thumb} aria-hidden="true">รูปสินค้า</div>
          <strong>{selected.name}</strong>
          <small>{selectedProduct?.sources.map(s => s.seller).join(", ")}</small>
          <b className={styles.detailPrice}>{selectedProduct?.demo_price ? baht(price(selectedProduct)) : "ไม่มีราคา"}</b>
          {selectedProduct && <div className={styles.sizes}>
            <span><small>กว้าง</small>{cm(selectedProduct.dimensions.width)}</span>
            <span><small>ลึก</small>{cm(selectedProduct.dimensions.depth)}</span>
            <span><small>สูง</small>{cm(selectedProduct.dimensions.height)}</span>
          </div>}
          <p>หมุนอยู่ {Math.round(((selected.transform.rotation[1] * 180 / Math.PI) % 360 + 360) % 360)}° กด R เพื่อหมุนทีละ 90°</p>
          {selectedProduct?.sources.filter(s => s.product_url).map(s => (
            <a key={s.seller} className={styles.storeLink} href={s.product_url!} target="_blank" rel="noreferrer">ดูหน้าร้าน {s.seller}</a>
          ))}
        </aside>}

        {help && <aside className={styles.detail} aria-label="วิธีใช้">
          <div className={styles.detailHead}><h2>วิธีใช้</h2><IconButton icon="x" label="ปิดวิธีใช้" onClick={() => setHelp(false)} /></div>
          <dl className={styles.help}>
            <dt>วางของ</dt><dd>กด + ที่การ์ด หรือลากการ์ดไปวางในห้อง</dd>
            <dt>ย้ายของ</dt><dd>ลากของในห้องไปตรงที่ชอบ</dd>
            <dt>หมุนมุมมอง</dt><dd>ลากที่พื้นที่ว่าง เลื่อนล้อเมาส์เพื่อซูม</dd>
            <dt>หมุนของ</dt><dd>เลือกของแล้วกด R หรือปุ่มหมุน</dd>
            <dt>ลบของ</dt><dd>เลือกของแล้วกด Delete</dd>
            <dt>ย้อนกลับ / ทำซ้ำ</dt><dd>Ctrl+Z / Ctrl+Y</dd>
          </dl>
          <Button variant="secondary" onClick={() => { setHelp(false); setCollapsed(false); setCoach(0); }}>ดูคำแนะนำอีกครั้ง</Button>
        </aside>}
      </div>

      <ShareDialog dialogRef={shareRef} sceneId={scene.manifest.scene_id} revision={revision} dirty={dirty} save={save} canvas={canvasRef} name={project.name} />
    </div>
  );
}

function RailItem({ icon, label, active, onClick }: { icon: IconName; label: string; active: boolean; onClick: () => void }) {
  return <button className={styles.railItem} aria-current={active || undefined} onClick={onClick}><Icon name={icon} size={22} /><span>{label}</span></button>;
}

// L1-L2: create, copy, preview and revoke a view-only link; download a PNG of the room.
function ShareDialog({ dialogRef, sceneId, revision, dirty, save, canvas, name }:
  { dialogRef: React.RefObject<HTMLDialogElement | null>; sceneId: string; revision: number; dirty: boolean; save: () => Promise<void>; canvas: React.RefObject<HTMLCanvasElement | null>; name: string }) {
  const [share, setShare] = useState<{ token: string; view_url: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState("");
  async function create() {
    setBusy(true); setError("");
    try {
      if (dirty) await save();
      setShare(await apiRequest(`/scenes/${sceneId}/shares/`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ revision, kind: "layout" }) }));
    } catch { setError("สร้างลิงก์ไม่ได้ ลองอีกครั้ง"); }
    finally { setBusy(false); }
  }
  async function revoke() {
    if (!share) return;
    setBusy(true);
    try { await apiRequest(`/shares/${share.token}/`, { method: "DELETE" }); setShare(null); setCopied(false); }
    catch { setError("ปิดลิงก์ไม่ได้ ลองอีกครั้ง"); }
    finally { setBusy(false); }
  }
  function download() {
    const url = canvas.current?.toDataURL("image/png");
    if (!url) return;
    const link = document.createElement("a");
    link.href = url; link.download = `${name}.png`; link.click();
  }
  return (
    <dialog ref={dialogRef} className={styles.dialog} aria-labelledby="share-title" onClose={() => setCopied(false)}>
      <div className={styles.detailHead}><h2 id="share-title">แชร์ hong นี้</h2>
        <IconButton icon="x" label="ปิด" onClick={() => dialogRef.current?.close()} /></div>
      <p>คนที่มีลิงก์ดูห้องได้อย่างเดียว แก้ไม่ได้</p>
      {error && <Alert tone="danger" title={error} />}
      {share ? <>
        <div className={styles.linkRow}>
          <span className={styles.link}><Icon name="link" size={18} /><input readOnly value={share.view_url} aria-label="ลิงก์ห้อง" onFocus={event => event.target.select()} /></span>
          <Button onClick={() => void navigator.clipboard.writeText(share.view_url).then(() => setCopied(true))}>
            <Icon name={copied ? "check" : "copy"} size={16} />{copied ? "คัดลอกแล้ว" : "คัดลอกลิงก์"}</Button>
        </div>
        <a className={styles.storeLink} href={share.view_url} target="_blank" rel="noreferrer"><Icon name="eye" size={16} />เปิดดูแบบที่คนอื่นเห็น</a>
      </> : <Button disabled={busy} onClick={() => void create()}><Icon name="link" size={16} />{busy ? "กำลังสร้างลิงก์…" : "สร้างลิงก์ดูอย่างเดียว"}</Button>}
      <div className={styles.dialogFoot}>
        <Button variant="secondary" onClick={download}><Icon name="download" size={16} />ดาวน์โหลดรูป PNG</Button>
        {share && <Button variant="ghost" disabled={busy} onClick={() => void revoke()}>ปิดลิงก์</Button>}
      </div>
    </dialog>
  );
}
