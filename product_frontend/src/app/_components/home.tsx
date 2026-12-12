"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { apiRequest, ApiError } from "@/lib/api";
import { Editor } from "./scene-editor";

type Project = { id: string; name: string; current_scene_id: string | null; updated_at: string };
type Product = { asset_id: string; id: string; name: string; category: string; styles: string[]; dimensions: { width: number; depth: number; height: number }; sources: { seller: string; product_url: string | null; shop_contact: string | null }[] };
type Page<T> = { items: T[]; next_cursor: string | null };
type User = { username: string };
type Scene = import("./scene-editor").Scene;

async function allPages<T>(path: string): Promise<T[]> {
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

function ProductCatalog({ products, category, setCategory, style, setStyle }: { products: Product[]; category: string; setCategory: (value: string) => void; style: string; setStyle: (value: string) => void }) {
  const categories = Array.from(new Set(products.map(product => product.category))).sort();
  const styles = Array.from(new Set(products.flatMap(product => product.styles))).sort();
  const visible = products.filter(product => (!category || product.category === category) && (!style || product.styles.includes(style)));
  return <section className="section catalog"><p className="kicker">CURATED FOR YOUR ROOM</p><h2>ของแต่งห้อง</h2><p>สินค้าจากร้านค้าที่คัดสรรสำหรับโปรเจกต์ของคุณ</p>
    <div className="dimensions"><label>ประเภท<select value={category} onChange={e => setCategory(e.target.value)}><option value="">ทั้งหมด</option>{categories.map(value => <option key={value} value={value}>{value}</option>)}</select></label><label>สไตล์<select value={style} onChange={e => setStyle(e.target.value)}><option value="">ทั้งหมด</option>{styles.map(value => <option key={value} value={value}>{value}</option>)}</select></label></div>
    {visible.length ? visible.map(product => <div className="product" key={product.id}><div className="product-icon">▤</div><div><strong>{product.name}</strong><small>{product.dimensions.width} × {product.dimensions.depth} × {product.dimensions.height} ม.</small>{product.sources.map((source, index) => <div key={`${source.seller}-${index}`}><small>{source.seller}{source.shop_contact && <> · ติดต่อ {source.shop_contact}</>}</small>{source.product_url && <a href={source.product_url} target="_blank" rel="noreferrer">ดูสินค้าที่ {source.seller} ↗</a>}</div>)}</div></div>) : <div className="empty">ไม่พบสินค้าในแค็ตตาล็อก</div>}
  </section>;
}

export default function Home() {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [projects, setProjects] = useState<Project[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [selected, setSelected] = useState<{ project: Project; scene: Scene | null } | null>(null);
  const [openGeneration, setOpenGeneration] = useState(0);
  const [name, setName] = useState("");
  const [width, setWidth] = useState("4");
  const [length, setLength] = useState("5");
  const [height, setHeight] = useState("2.7");
  const [busy, setBusy] = useState(false);
  const [dirty, setDirty] = useState(false);
  const [roomWidth, setRoomWidth] = useState("4");
  const [roomLength, setRoomLength] = useState("5");
  const [roomHeight, setRoomHeight] = useState("2.7");
  const [category, setCategory] = useState("");
  const [style, setStyle] = useState("");

  const refresh = useCallback(async () => {
    const [p, c] = await Promise.all([allPages<Project>("/projects/"), allPages<Product>("/catalog/products/")]);
    setProjects(p); setProducts(c);
  }, []);
  useEffect(() => {
    if (!dirty) return;
    const warn = (event: BeforeUnloadEvent) => { event.preventDefault(); };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty]);
  function confirmDiscard() {
    return !dirty || window.confirm("มีการแก้ไขที่ยังไม่ได้บันทึก ต้องการออกจากห้องนี้หรือไม่?");
  }
  function closeProject() {
    if (!confirmDiscard()) return;
    setDirty(false);
    setSelected(null);
  }
  useEffect(() => {
    async function init() {
      try { const account = await apiRequest<User>("/auth/me/"); setUser(account); await refresh(); }
      catch (e) { if (!(e instanceof ApiError && e.status === 401)) setError("เชื่อมต่อบริการไม่ได้ กรุณาตรวจสอบว่า backend ทำงานอยู่"); }
      finally { setLoading(false); }
    }
    void init();
  }, [refresh]);
  async function createProject(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError("");
    try {
      const project = await apiRequest<Project>("/projects/", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name }) });
      try {
        await apiRequest(`/projects/${project.id}/manual-scene/`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ shape: "rectangle", width: Number(width), length: Number(length), height: Number(height) }) });
      } catch { setError("สร้างโปรเจกต์แล้ว แต่สร้างห้องไม่สำเร็จ โปรเจกต์ยังอยู่ในรายการ"); await refresh(); return; }
      setName(""); await refresh();
    } catch { setError("สร้างโปรเจกต์ไม่สำเร็จ กรุณาตรวจสอบการเชื่อมต่อและลองอีกครั้ง"); }
    finally { setBusy(false); }
  }
  async function openProject(project: Project) {
    if (!confirmDiscard()) return;
    setError("");
    try { const scene = project.current_scene_id ? await apiRequest<Scene>(`/scenes/${project.current_scene_id}/`) : null; setDirty(false); setOpenGeneration(value => value + 1); setSelected({ project, scene }); }
    catch { setError("เปิดโปรเจกต์ไม่ได้ กรุณาลองอีกครั้ง"); }
  }
  async function createRoom(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selected || selected.scene) return;
    setBusy(true); setError("");
    try {
      await apiRequest(`/projects/${selected.project.id}/manual-scene/`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ shape: "rectangle", width: Number(roomWidth), length: Number(roomLength), height: Number(roomHeight) }) });
      const project = await apiRequest<Project>(`/projects/${selected.project.id}/`);
      if (!project.current_scene_id) throw new Error("Scene is missing");
      const scene = await apiRequest<Scene>(`/scenes/${project.current_scene_id}/`);
      setSelected({ project, scene });
      await refresh();
    } catch (e) {
      if (e instanceof ApiError && e.status === 409) {
        setError("โปรเจกต์นี้มีห้องแล้ว กรุณาเลือกโปรเจกต์อีกครั้งเพื่อเปิดห้องล่าสุด");
        await refresh();
      } else setError("สร้างห้องไม่สำเร็จ กรุณาตรวจสอบขนาดห้องและลองอีกครั้ง");
    } finally { setBusy(false); }
  }
  async function logout() {
    if (!confirmDiscard()) return;
    try { await apiRequest("/auth/logout/", { method: "POST" }); setUser(null); setProjects([]); setProducts([]); setDirty(false); setSelected(null); }
    catch { setError("ออกจากระบบไม่สำเร็จ กรุณาลองอีกครั้ง"); }
  }
  return <div className="shell">
    <aside className="sidebar">
      <Link className="brand" href="/"><span className="brand-mark">▦</span><span>room<span className="brand-light">space</span><small>DESIGN YOUR SPACE</small></span></Link>
      <div className="nav-label">พื้นที่ของคุณ</div>
      <button className="nav active" onClick={closeProject}><span>⌂</span> ภาพรวม</button>
      {process.env.NEXT_PUBLIC_FURNITURE_DEMO === "true" && (
        <a className="nav" href="/furniture-mvp/index.html" target="_blank" rel="noopener" aria-label="ทดลองจัดห้อง 3 มิติ (เปิดแท็บใหม่)">
          <span aria-hidden="true">◇</span> ทดลองจัดห้อง 3 มิติ
        </a>
      )}
      <div className="side-bottom"><div className="side-note"><span>✳</span><strong>ค่อย ๆ สร้างพื้นที่<br />ที่เป็นคุณ</strong><p>เริ่มจากขนาดห้อง แล้วเติมไอเดียลงไป</p></div><div className="account">{user ? <><span className="avatar">{user.username.slice(0, 1).toUpperCase()}</span><span className="account-name">{user.username}<small>บัญชีของคุณ</small></span><button onClick={logout}>ออก</button></> : <a href="/api/v1/auth/google/start/">เข้าสู่ระบบด้วย Google</a>}</div></div>
    </aside>
    <main className="main">
      <header className="topbar"><span>พื้นที่ของคุณ</span><span className="top-status"><i /> {user ? "เชื่อมต่อบัญชีแล้ว" : "Room Planner PoC"}</span></header>
      {error && <div className="alert" role="alert">{error} <button onClick={() => setError("")} aria-label="ปิด">×</button></div>}
      <div className="content">
        <section className="welcome"><div><p className="kicker">ยินดีต้อนรับสู่ ROOMSPACE</p><h1>พื้นที่ดี ๆ<br /><span>เริ่มที่ไอเดียของคุณ</span></h1><p>วางแผนห้องในแบบที่อยากอยู่ เริ่มจากพื้นที่ว่าง แล้วค่อยเติมสิ่งที่ใช่ลงไป</p>{user ? <a className="primary" href="#new-room">สร้างห้องใหม่ <span>＋</span></a> : <a className="primary" href="/api/v1/auth/google/start/">เข้าสู่ระบบเพื่อเริ่มต้น <span>↗</span></a>}</div><div className="hero-art" aria-hidden="true"><div className="sun"/><div className="art-wall"/><div className="art-floor"/><div className="art-window"><i/><i/></div><div className="art-frame"/><div className="art-sofa"><i/><b/></div><div className="art-table"/><div className="art-plant">✳</div><span className="art-caption">A LITTLE MORE ROOM TO LIVE</span></div></section>
        {loading ? <p className="muted">กำลังโหลดพื้นที่ของคุณ...</p> : user ? <><section className="section"><div className="section-head"><div><p className="kicker">YOUR PROJECTS</p><h2>ห้องของคุณ <span className="count">{projects.length}</span></h2><p>ไอเดียทั้งหมดของคุณอยู่ที่นี่</p></div><a className="text-link" href="#new-room">＋ สร้างห้องใหม่</a></div><div className="project-grid">{projects.map((project, index) => <button className="project-card" key={project.id} onClick={() => void openProject(project)}><div className={`project-art art-${index % 3}`}><span>▱</span></div><div className="project-info"><strong>{project.name}</strong><span>{project.current_scene_id ? "ห้องที่บันทึกแล้ว" : "ยังไม่มีห้อง"}</span><small>อัปเดต {new Date(project.updated_at).toLocaleDateString("th-TH")}</small></div><b>↗</b></button>)}{projects.length === 0 && <div className="empty">ยังไม่มีโปรเจกต์ เริ่มสร้างห้องแรกของคุณด้านล่างได้เลย</div>}</div></section>
        {selected && <section className="detail"><button className="close" onClick={closeProject} aria-label="ปิดรายละเอียด">×</button><p className="kicker">รายละเอียดโปรเจกต์</p><h2>{selected.project.name}</h2>{selected.scene ? <p>ห้อง {selected.scene.manifest.room.shape ?? selected.scene.manifest.room.source} · เวอร์ชัน {selected.scene.manifest.revision} · วัตถุ {selected.scene.manifest.objects.length} ชิ้น</p> : <><p>โปรเจกต์นี้ยังไม่มีห้อง ระบุขนาดเพื่อสร้างห้องในโปรเจกต์นี้</p><form className="create" onSubmit={createRoom}><div className="dimensions"><label>กว้าง (ม.)<input type="number" required min="0.01" max="10000" step="0.01" value={roomWidth} onChange={e => setRoomWidth(e.target.value)} /></label><label>ยาว (ม.)<input type="number" required min="0.01" max="10000" step="0.01" value={roomLength} onChange={e => setRoomLength(e.target.value)} /></label><label>สูง (ม.)<input type="number" required min="0.01" max="10000" step="0.01" value={roomHeight} onChange={e => setRoomHeight(e.target.value)} /></label></div><button className="primary" disabled={busy}>{busy ? "กำลังสร้างห้อง..." : "สร้างห้องในโปรเจกต์นี้"}</button></form></>}{selected.scene && <Editor key={`${selected.project.id}-${openGeneration}`} scene={selected.scene} products={products} onDirtyChange={setDirty} />}</section>}
        <div className="lower-grid"><section className="section create" id="new-room"><p className="kicker">START WITH YOUR SPACE</p><h2>สร้างห้องใหม่</h2><p>ระบุขนาดห้องสี่เหลี่ยมเพื่อเริ่มโปรเจกต์</p><form onSubmit={createProject}><label>ชื่อโปรเจกต์<input required maxLength={255} value={name} onChange={e => setName(e.target.value)} placeholder="เช่น ห้องนั่งเล่นของฉัน" /></label><div className="dimensions"><label>กว้าง (ม.)<input type="number" required min="0.01" max="10000" step="0.01" value={width} onChange={e => setWidth(e.target.value)} /></label><label>ยาว (ม.)<input type="number" required min="0.01" max="10000" step="0.01" value={length} onChange={e => setLength(e.target.value)} /></label><label>สูง (ม.)<input type="number" required min="0.01" max="10000" step="0.01" value={height} onChange={e => setHeight(e.target.value)} /></label></div><button className="primary" disabled={busy}>{busy ? "กำลังสร้าง..." : "สร้างโปรเจกต์"} <span>＋</span></button></form></section><ProductCatalog products={products} category={category} setCategory={setCategory} style={style} setStyle={setStyle} /></div></> : <section className="section guest"><div><p className="kicker">YOUR SPACE, YOUR IDEAS</p><h2>พร้อมเริ่มจัดห้องหรือยัง?</h2><p>เข้าสู่ระบบเพื่อสร้างโปรเจกต์ส่วนตัว ดูสินค้า และทดลองจัดห้อง 3D</p></div><a className="secondary" href="/api/v1/auth/google/start/">เข้าสู่ระบบด้วย Google ↗</a></section>}
        <footer>ROOMSPACE <span>ออกแบบพื้นที่ที่เป็นคุณ</span><span>Proof of concept</span></footer></div>
    </main>
  </div>;
}
