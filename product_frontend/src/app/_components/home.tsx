"use client";

import { useCallback, useEffect, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import styles from "../hongchan.module.css";
import { apiRequest, ApiError } from "@/lib/api";
import { MockPhoto } from "./mock-photo";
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
  return <section className="section catalog"><h2>ของแต่งห้อง</h2><p>สินค้าจากร้านค้าที่คัดสรรสำหรับโปรเจกต์ของคุณ</p>
    <div className="dimensions"><label>ประเภท<select value={category} onChange={e => setCategory(e.target.value)}><option value="">ทั้งหมด</option>{categories.map(value => <option key={value} value={value}>{value}</option>)}</select></label><label>สไตล์<select value={style} onChange={e => setStyle(e.target.value)}><option value="">ทั้งหมด</option>{styles.map(value => <option key={value} value={value}>{value}</option>)}</select></label></div>
    {visible.length ? visible.map(product => <div className="product" key={product.id}><div className="product-icon">▤</div><div><strong>{product.name}</strong><small>{product.dimensions.width} × {product.dimensions.depth} × {product.dimensions.height} ม.</small>{product.sources.map((source, index) => <div key={`${source.seller}-${index}`}><small>{source.seller}{source.shop_contact && <> · ติดต่อ {source.shop_contact}</>}</small>{source.product_url && <a href={source.product_url} target="_blank" rel="noreferrer">ดูสินค้าที่ {source.seller} ↗</a>}</div>)}</div></div>) : <div className="empty">ไม่พบสินค้าในแค็ตตาล็อก</div>}
  </section>;
}

export default function Home() {
  const [creating, setCreating] = useState(false);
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
    setCreating(false);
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
      const updated = await apiRequest<Project>(`/projects/${project.id}/`);
      await openProject(updated);
    } catch { setError("สร้างโปรเจกต์ไม่สำเร็จ กรุณาตรวจสอบการเชื่อมต่อและลองอีกครั้ง"); }
    finally { setBusy(false); }
  }
  async function openProject(project: Project) {
    if (!confirmDiscard()) return;
    setError("");
    try { const scene = project.current_scene_id ? await apiRequest<Scene>(`/scenes/${project.current_scene_id}/`) : null; setDirty(false); setOpenGeneration(value => value + 1); setSelected({ project, scene }); }
    catch { setError("เปิดโปรเจกต์ไม่ได้ กรุณาลองอีกครั้ง"); }
  }
  async function createPhotoProject() {
    setBusy(true);
    setError("");
    try {
      const project = await apiRequest<Project>("/projects/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name }),
      });
      setName("");
      await openProject(project);
      await refresh();
    } catch {
      setError("สร้างโปรเจกต์ไม่สำเร็จ กรุณาลองอีกครั้ง");
    } finally {
      setBusy(false);
    }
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
    try { await apiRequest("/auth/logout/", { method: "POST" }); setUser(null); setProjects([]); setProducts([]); setDirty(false); setSelected(null); setCreating(false); }
    catch { setError("ออกจากระบบไม่สำเร็จ กรุณาลองอีกครั้ง"); }
  }
  const demoEnabled = process.env.NEXT_PUBLIC_FURNITURE_DEMO === "true";

  return (
    <div className={styles.site}>
      <header className={styles.siteHeader}>
        <div className={styles.headerInner}>
          <Link className={styles.wordmark} href="/"><span aria-hidden="true">h</span>hongchan</Link>
          <nav className={styles.siteNav} aria-label="เมนูหลัก">
            {user ? (
              <>
                <button className={styles.navLink} onClick={closeProject}>โปรเจกต์ของฉัน</button>
                {demoEnabled && <Link href="/design-room/">ทดลองจัดห้อง 3 มิติ</Link>}
                <Link href="/cart/" onClick={event => { if (!confirmDiscard()) event.preventDefault(); }}>ตะกร้าจำลอง</Link>
                <span className={styles.username}>{user.username}</span>
                <button className={styles.outline} onClick={logout}>ออกจากระบบ</button>
              </>
            ) : (
              <>
                <Link href="#how-it-works">วิธีใช้งาน</Link>
                <Link className={styles.outline} href="/signin/">เข้าสู่ระบบ</Link>
              </>
            )}
          </nav>
        </div>
      </header>

      <main className={user || loading ? styles.content : undefined}>
        {error && (
          <div className="alert" role="alert">
            {error} <button onClick={() => setError("")} aria-label="ปิด">×</button>
          </div>
        )}
        {loading ? <p className={styles.loading} role="status">กำลังโหลด…</p> : user ? (
          <>
            {!selected && !creating && <section className={styles.projectSection}>
              <div className={styles.sectionHeading}>
                <div>
                  <h1>โปรเจกต์ของฉัน</h1>

                </div>
                {projects.length > 0 && <button className={styles.action} onClick={() => setCreating(true)}>＋ สร้างห้องใหม่</button>}
              </div>
              <div className={styles.projectGrid}>
                {projects.map(project => (
                  <button className={styles.projectCard} key={project.id} onClick={() => void openProject(project)}>
                    <div className={styles.projectCover} aria-hidden="true">▱</div>
                    <div className={styles.projectInfo}>
                      <strong>{project.name}</strong>
                      <span>{project.current_scene_id ? "ห้องที่บันทึกแล้ว" : "ยังไม่มีห้อง"}</span>
                      <small>อัปเดต {new Date(project.updated_at).toLocaleDateString("th-TH")}</small>
                    </div>
                  </button>
                ))}
                {projects.length === 0 && <div className={styles.emptyProjects}><div className={styles.projectCover} aria-hidden="true">▱</div><h2>ยังไม่มีห้องเลย</h2><p>เริ่มจากขนาดห้องหรือรูปตัวอย่าง แล้วลองจัดของได้เลย</p><button className={styles.action} onClick={() => setCreating(true)}>＋ สร้างห้องแรก</button></div>}
              </div>
            </section>}

            {selected && (
              <section className={styles.editorPanel}>
                <button className={styles.outline} onClick={closeProject}>← โปรเจกต์ของฉัน</button>
                <h2>{selected.project.name}</h2>
                {selected.scene ? (
                  <>
                    <p>เวอร์ชัน {selected.scene.manifest.revision} · วัตถุ {selected.scene.manifest.objects.length} ชิ้น</p>
                    <Editor key={`${selected.project.id}-${openGeneration}`} scene={selected.scene} products={products} onDirtyChange={setDirty} />
                  </>
                ) : (
                  <>
                    <MockPhoto key={selected.project.id} projectId={selected.project.id} onReady={sceneId => {
                      void openProject({ ...selected.project, current_scene_id: sceneId }).then(refresh)
                        .catch(() => setError("โหลดรายการโปรเจกต์ไม่ได้"));
                    }} />
                    <p>หรือระบุขนาดเพื่อสร้างห้องในโปรเจกต์นี้</p>
                    <form className="create" onSubmit={createRoom}>
                      <div className="dimensions">
                        <label>กว้าง (ม.)<input type="number" required min="0.01" max="10000" step="0.01" value={roomWidth} onChange={event => setRoomWidth(event.target.value)} /></label>
                        <label>ยาว (ม.)<input type="number" required min="0.01" max="10000" step="0.01" value={roomLength} onChange={event => setRoomLength(event.target.value)} /></label>
                        <label>สูง (ม.)<input type="number" required min="0.01" max="10000" step="0.01" value={roomHeight} onChange={event => setRoomHeight(event.target.value)} /></label>
                      </div>
                      <button className={styles.action} disabled={busy}>{busy ? "กำลังสร้างห้อง…" : "สร้างห้องในโปรเจกต์นี้"}</button>
                    </form>
                  </>
                )}
              </section>
            )}

            {creating && !selected && <div className={styles.setup}>
              <Image className={styles.heroImage} src="/hongchan-room.png" width={960} height={720} alt="ตัวอย่างห้องที่จัดแล้ว" />
              <section className={styles.panel} id="new-room">
                <button className={styles.outline} type="button" onClick={closeProject}>← โปรเจกต์ของฉัน</button>
                <h1>ขนาดห้อง</h1>
                <p>ระบุขนาดห้องสี่เหลี่ยมเพื่อเริ่มโปรเจกต์</p>
                <form onSubmit={createProject}>
                  <label>ชื่อโปรเจกต์<input required maxLength={255} value={name} onChange={event => setName(event.target.value)} placeholder="เช่น ห้องนั่งเล่นของฉัน" /></label>
                  <div className="dimensions">
                    <label>กว้าง (ม.)<input type="number" required min="0.01" max="10000" step="0.01" value={width} onChange={event => setWidth(event.target.value)} /></label>
                    <label>ยาว (ม.)<input type="number" required min="0.01" max="10000" step="0.01" value={length} onChange={event => setLength(event.target.value)} /></label>
                    <label>สูง (ม.)<input type="number" required min="0.01" max="10000" step="0.01" value={height} onChange={event => setHeight(event.target.value)} /></label>
                  </div>
                  <button className={styles.action} disabled={busy}>{busy ? "กำลังสร้าง…" : "สร้างจากขนาดห้อง"}</button>
                  <button className={styles.outline} type="button" disabled={busy || !name.trim()} onClick={() => void createPhotoProject()}>เริ่มจากรูปตัวอย่าง</button>
                </form>
              </section>
            </div>}
            {!creating && !selected && products.length > 0 && <ProductCatalog products={products} category={category} setCategory={setCategory} style={style} setStyle={setStyle} />}
          </>
        ) : (
          <>
            <section className={styles.hero}>
              <div>
                <h1>ถ่ายรูปห้อง<br />แล้วลองจัดของจริงก่อนซื้อ</h1>
                <p>ห้องชั้นให้คุณลองจัดเฟอร์นิเจอร์จากร้านค้าลงในห้อง 3 มิติ ดูว่าวางได้ไหม ก่อนตัดสินใจซื้อ</p>
                <div className={styles.heroActions}>
                  <Link className={styles.action} href="/signin/">เริ่มจัดห้องฟรี</Link>
                  {demoEnabled && <Link className={styles.outline} href="/design-room/">ดูห้องตัวอย่าง</Link>}
                </div>
                <p className={styles.heroNote}>ไม่ต้องติดตั้งอะไร ใช้บนคอมพิวเตอร์</p>
              </div>
              <Image className={styles.heroImage} src="/hongchan-room.png" alt="ตัวอย่างห้อง 3 มิติ" width={960} height={720} sizes="(max-width: 760px) 100vw, 50vw" preload />
            </section>
            <section className={styles.steps} id="how-it-works">
              <h2>จัดห้องของคุณใน 3 ขั้น</h2>
              <ol>
                {[
                  ["เลือกแบบห้อง", "ระบุขนาดห้อง หรือใช้รูปตัวอย่างเพื่อทดลองสร้างห้อง 3D"],
                  ["ลากของจริงลงห้อง", "เลือกสินค้าจากแค็ตตาล็อก แล้วลองวางให้พอดีกับพื้นที่"],
                  ["สรุปรายการของ", "บันทึกห้อง แชร์แบบ หรือทดลองชำระเงินจำลอง"],
                ].map(([title, detail], index) => (
                  <li key={title}>
                    <span className={styles.stepNumber} aria-hidden="true">{index + 1}</span>
                    <div className={styles.stepImage} aria-hidden="true">
                      <span>{["▱", "＋", "✓"][index]}</span>
                    </div>
                    <h3>{title}</h3><p>{detail}</p>
                  </li>
                ))}
              </ol>
            </section>
            <section className={styles.callToAction}>
              <h2>ห้องชั้นยังโล่งอยู่ใช่ไหม</h2>
              <Link className={styles.action} href="/signin/">เริ่มจัดห้องฟรี</Link>
            </section>
            <footer className={styles.footer}>© 2569 hongchan</footer>
          </>
        )}
      </main>
    </div>
  );
}
