"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { apiRequest, ApiError } from "@/lib/api";

type Project = { id: string; name: string; current_scene_id: string | null; updated_at: string };
type Product = { id: string; name: string; category: string; styles: string[]; dimensions: { width: number; depth: number; height: number }; sources: { seller: string; product_url: string | null; shop_contact: string | null }[] };
type Page<T> = { items: T[]; next_cursor: string | null };
type User = { username: string };
type Scene = { manifest: { revision: number; room: { shape?: string; footprint?: number[][]; height?: number; source: string }; objects: unknown[] } };

export default function Home() {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [projects, setProjects] = useState<Project[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [view, setView] = useState<"home" | "studio">("home");
  const [selected, setSelected] = useState<{ project: Project; scene: Scene | null } | null>(null);
  const [name, setName] = useState("");
  const [width, setWidth] = useState("4");
  const [length, setLength] = useState("5");
  const [height, setHeight] = useState("2.7");
  const [busy, setBusy] = useState(false);

  const refresh = useCallback(async () => {
    const [p, c] = await Promise.all([apiRequest<Page<Project>>("/projects/?limit=100"), apiRequest<Page<Product>>("/catalog/products/?limit=100")]);
    setProjects(p.items); setProducts(c.items);
  }, []);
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
    setError("");
    try { const scene = project.current_scene_id ? await apiRequest<Scene>(`/scenes/${project.current_scene_id}/`) : null; setSelected({ project, scene }); }
    catch { setError("เปิดโปรเจกต์ไม่ได้ กรุณาลองอีกครั้ง"); }
  }
  async function logout() {
    try { await apiRequest("/auth/logout/", { method: "POST" }); setUser(null); setProjects([]); setProducts([]); setView("home"); setSelected(null); }
    catch { setError("ออกจากระบบไม่สำเร็จ กรุณาลองอีกครั้ง"); }
  }
  return <div className="shell">
    <aside className="sidebar">
      <Link className="brand" href="/"><span className="brand-mark">▦</span><span>room<span className="brand-light">space</span><small>DESIGN YOUR SPACE</small></span></Link>
      <div className="nav-label">พื้นที่ของคุณ</div>
      <button className={view === "home" ? "nav active" : "nav"} onClick={() => { setView("home"); setSelected(null); }}><span>⌂</span> ภาพรวม</button>
      <button className={view === "studio" ? "nav active" : "nav"} disabled={!user} onClick={() => setView("studio")}><span>▧</span> ห้องทดลอง 3D <em>ทดลอง</em></button>
      <div className="side-bottom"><div className="side-note"><span>✳</span><strong>ค่อย ๆ สร้างพื้นที่<br />ที่เป็นคุณ</strong><p>เริ่มจากขนาดห้อง แล้วเติมไอเดียลงไป</p></div><div className="account">{user ? <><span className="avatar">{user.username.slice(0, 1).toUpperCase()}</span><span className="account-name">{user.username}<small>บัญชีของคุณ</small></span><button onClick={logout}>ออก</button></> : <a href="/api/v1/auth/google/start/">เข้าสู่ระบบด้วย Google</a>}</div></div>
    </aside>
    <main className="main">
      <header className="topbar"><span>{view === "studio" ? "ห้องทดลอง 3D" : "พื้นที่ของคุณ"}</span><span className="top-status"><i /> {user ? "เชื่อมต่อบัญชีแล้ว" : "Room Planner PoC"}</span></header>
      {error && <div className="alert" role="alert">{error} <button onClick={() => setError("")} aria-label="ปิด">×</button></div>}
      {view === "studio" && user ? <section className="studio-page"><div className="section-head"><div><p className="kicker">ROOM STUDIO</p><h1>ลองจัดห้องในแบบของคุณ</h1><p>พื้นที่ทดลองจาก Room Studio ใช้เมาส์หมุนมุมมอง เลือกและปรับวัตถุได้</p></div><button className="secondary" onClick={() => setView("home")}>กลับไปโปรเจกต์</button></div><div className="studio-notice">ห้องตัวอย่างนี้แยกจากโปรเจกต์ที่บันทึกบนเซิร์ฟเวอร์ ใช้ Export layout เพื่อเก็บงานลงเครื่อง</div><iframe title="Room Studio ห้องทดลองจัดห้อง 3D" src="/room-studio/index.html" className="studio-frame" /></section> : <div className="content">
        <section className="welcome"><div><p className="kicker">ยินดีต้อนรับสู่ ROOMSPACE</p><h1>พื้นที่ดี ๆ<br /><span>เริ่มที่ไอเดียของคุณ</span></h1><p>วางแผนห้องในแบบที่อยากอยู่ เริ่มจากพื้นที่ว่าง แล้วค่อยเติมสิ่งที่ใช่ลงไป</p>{user ? <a className="primary" href="#new-room">สร้างห้องใหม่ <span>＋</span></a> : <a className="primary" href="/api/v1/auth/google/start/">เข้าสู่ระบบเพื่อเริ่มต้น <span>↗</span></a>}</div><div className="hero-art" aria-hidden="true"><div className="sun"/><div className="art-wall"/><div className="art-floor"/><div className="art-window"><i/><i/></div><div className="art-frame"/><div className="art-sofa"><i/><b/></div><div className="art-table"/><div className="art-plant">✳</div><span className="art-caption">A LITTLE MORE ROOM TO LIVE</span></div></section>
        {loading ? <p className="muted">กำลังโหลดพื้นที่ของคุณ...</p> : user ? <><section className="section"><div className="section-head"><div><p className="kicker">YOUR PROJECTS</p><h2>ห้องของคุณ <span className="count">{projects.length}</span></h2><p>ไอเดียทั้งหมดของคุณอยู่ที่นี่</p></div><a className="text-link" href="#new-room">＋ สร้างห้องใหม่</a></div><div className="project-grid">{projects.map((project, index) => <button className="project-card" key={project.id} onClick={() => void openProject(project)}><div className={`project-art art-${index % 3}`}><span>▱</span></div><div className="project-info"><strong>{project.name}</strong><span>{project.current_scene_id ? "ห้องที่บันทึกแล้ว" : "ยังไม่มีห้อง"}</span><small>อัปเดต {new Date(project.updated_at).toLocaleDateString("th-TH")}</small></div><b>↗</b></button>)}{projects.length === 0 && <div className="empty">ยังไม่มีโปรเจกต์ เริ่มสร้างห้องแรกของคุณด้านล่างได้เลย</div>}</div></section>
        {selected && <section className="detail"><button className="close" onClick={() => setSelected(null)} aria-label="ปิดรายละเอียด">×</button><p className="kicker">รายละเอียดโปรเจกต์</p><h2>{selected.project.name}</h2>{selected.scene ? <p>ห้อง {selected.scene.manifest.room.shape ?? selected.scene.manifest.room.source} · เวอร์ชัน {selected.scene.manifest.revision} · วัตถุ {selected.scene.manifest.objects.length} ชิ้น</p> : <p>โปรเจกต์นี้ยังไม่มีห้อง</p>}<p className="muted">การแก้ไข scene ที่บันทึกและการเชื่อมกับ Room Studio กำลังพัฒนา</p></section>}
        <div className="lower-grid"><section className="section create" id="new-room"><p className="kicker">START WITH YOUR SPACE</p><h2>สร้างห้องใหม่</h2><p>ระบุขนาดห้องสี่เหลี่ยมเพื่อเริ่มโปรเจกต์</p><form onSubmit={createProject}><label>ชื่อโปรเจกต์<input required maxLength={255} value={name} onChange={e => setName(e.target.value)} placeholder="เช่น ห้องนั่งเล่นของฉัน" /></label><div className="dimensions"><label>กว้าง (ม.)<input type="number" required min="0.01" max="10000" step="0.01" value={width} onChange={e => setWidth(e.target.value)} /></label><label>ยาว (ม.)<input type="number" required min="0.01" max="10000" step="0.01" value={length} onChange={e => setLength(e.target.value)} /></label><label>สูง (ม.)<input type="number" required min="0.01" max="10000" step="0.01" value={height} onChange={e => setHeight(e.target.value)} /></label></div><button className="primary" disabled={busy}>{busy ? "กำลังสร้าง..." : "สร้างโปรเจกต์"} <span>＋</span></button></form></section><section className="section catalog"><p className="kicker">CURATED FOR YOUR ROOM</p><h2>ของแต่งห้อง</h2><p>สินค้าจากร้านค้าที่คัดสรรสำหรับโปรเจกต์ของคุณ</p>{products.length ? products.map(product => <div className="product" key={product.id}><div className="product-icon">▤</div><div><strong>{product.name}</strong><small>{product.dimensions.width} × {product.dimensions.depth} × {product.dimensions.height} ม.</small><small>{product.sources.map(s => s.seller).join(", ")}</small></div>{product.sources[0]?.product_url && <a href={product.sources[0].product_url} target="_blank" rel="noreferrer" aria-label={`ดู ${product.name} ที่ร้านค้า`}>↗</a>}</div>) : <div className="empty">ยังไม่มีสินค้าในแค็ตตาล็อก</div>}</section></div></> : <section className="section guest"><div><p className="kicker">YOUR SPACE, YOUR IDEAS</p><h2>พร้อมเริ่มจัดห้องหรือยัง?</h2><p>เข้าสู่ระบบเพื่อสร้างโปรเจกต์ส่วนตัว ดูสินค้า และทดลองจัดห้อง 3D</p></div><a className="secondary" href="/api/v1/auth/google/start/">เข้าสู่ระบบด้วย Google ↗</a></section>}
        <footer>ROOMSPACE <span>ออกแบบพื้นที่ที่เป็นคุณ</span><span>Proof of concept</span></footer></div>}
    </main>
  </div>;
}
