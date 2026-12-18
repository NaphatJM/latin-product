"use client";

import { useCallback, useEffect, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { BrandLogo } from "./brand-logo";
import styles from "../hongchan.module.css";
import { apiRequest, ApiError } from "@/lib/api";
import { MockPhoto } from "./mock-photo";
import HabitatEditor from "./habitat-editor";
import { Landing } from "./landing";
import { Button, TextField, buttonClass } from "./ui";

type Project = { id: string; name: string; current_scene_id: string | null; updated_at: string };
type Product = { asset_id: string; id: string; name: string; category: string; styles: string[]; dimensions: { width: number; depth: number; height: number }; sources: { seller: string; product_url: string | null; shop_contact: string | null }[] };
type Page<T> = { items: T[]; next_cursor: string | null };
type User = { username: string };
type Scene = import("./scene-editor").Scene;
const relative = new Intl.RelativeTimeFormat("th", { numeric: "auto" });
function timeAgo(iso: string) {
  const minutes = Math.round((new Date(iso).getTime() - Date.now()) / 60000);
  if (minutes > -60) return relative.format(minutes, "minute");
  if (minutes > -60 * 24) return relative.format(Math.round(minutes / 60), "hour");
  if (minutes > -60 * 24 * 30) return relative.format(Math.round(minutes / 1440), "day");
  return new Date(iso).toLocaleDateString("th-TH");
}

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
  const [method, setMethod] = useState<"size" | "photo" | null>(null);
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [projects, setProjects] = useState<Project[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [selected, setSelected] = useState<{ project: Project; scene: Scene | null } | null>(null);
  const [name, setName] = useState("");
  const [width, setWidth] = useState("4");
  const [length, setLength] = useState("5");
  const [height, setHeight] = useState("2.7");
  const [busy, setBusy] = useState(false);
  const [roomWidth, setRoomWidth] = useState("4");
  const [roomLength, setRoomLength] = useState("5");
  const [roomHeight, setRoomHeight] = useState("2.7");
  const [category, setCategory] = useState("");
  const [style, setStyle] = useState("");

  const refresh = useCallback(async () => {
    const [p, c] = await Promise.all([allPages<Project>("/projects/"), allPages<Product>("/catalog/products/")]);
    setProjects(p); setProducts(c);
  }, []);
  function closeProject() {
    setSelected(null);
    setCreating(false);
    setMethod(null);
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
      await openProject(project.id);
    } catch { setError("สร้างโปรเจกต์ไม่สำเร็จ กรุณาตรวจสอบการเชื่อมต่อและลองอีกครั้ง"); }
    finally { setBusy(false); }
  }
  async function openProject(projectId: string) {
    setError("");
    try {
      const project = await apiRequest<Project>(`/projects/${projectId}/`);
      const scene = project.current_scene_id ? await apiRequest<Scene>(`/scenes/${project.current_scene_id}/`) : null;
      setSelected({ project, scene });
    }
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
      await openProject(project.id);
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
    try { await apiRequest("/auth/logout/", { method: "POST" }); setUser(null); setProjects([]); setProducts([]); closeProject(); }
    catch { setError("ออกจากระบบไม่สำเร็จ กรุณาลองอีกครั้ง"); }
  }

  return (
    <div className={styles.site}>
      <a className={styles.skip} href="#main">ข้ามไปที่เนื้อหา</a>
      <header className={`${styles.siteHeader} ${!user ? styles.landingHeader : ""}`}>
        <div className={styles.headerInner}>
          <BrandLogo />
          <nav className={styles.siteNav} aria-label="เมนูหลัก">
            {user ? (
              <>
                <button className={styles.navLink} aria-current={!selected && !creating ? "page" : undefined} onClick={closeProject}>โปรเจกต์ของฉัน</button>
                <Link className={styles.navLink} href="/cart/">ตะกร้าจำลอง</Link>
                <details className={styles.account}>
                  <summary className={styles.avatar} aria-label={`บัญชี ${user.username}`}>{user.username.slice(0, 1).toUpperCase()}</summary>
                  <div className={styles.menu}>
                    <p className={styles.username}>{user.username}</p>
                    <button className={styles.menuItem} data-tone="danger" onClick={logout}>ออกจากระบบ</button>
                  </div>
                </details>
              </>
            ) : (
              <>
                <Link className={styles.navLink} href="#how-it-works">วิธีใช้งาน</Link>
                <Link className={buttonClass("secondary", "md", styles.navSignIn)} href="/signin/">เข้าสู่ระบบ</Link>
              </>
            )}
          </nav>
        </div>
      </header>

      <main id="main" className={selected?.scene ? styles.projectWorkspace : user || loading ? styles.content : undefined}>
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
                {projects.length > 0 && <Button onClick={() => setCreating(true)}>＋ สร้างห้องใหม่</Button>}
              </div>
              <div className={styles.projectGrid}>
                {projects.map(project => (
                  <button className={styles.projectCard} key={project.id} onClick={() => void openProject(project.id)}>
                    <div className={styles.projectCover} aria-hidden="true">รูปห้อง</div>
                    <div className={styles.projectInfo}>
                      <strong>{project.name}</strong>
                      <span>{project.current_scene_id ? "จัดห้องไว้แล้ว" : "ยังไม่ได้สร้างห้อง"}</span>
                      <small>แก้ล่าสุด {timeAgo(project.updated_at)}</small>
                    </div>
                  </button>
                ))}
                {projects.length === 0 && <div className={styles.emptyProjects}><span className={styles.emptyIcon} aria-hidden="true">⌂</span><h2>ยังไม่มี hong สักห้อง</h2><p>เริ่มจากขนาดห้องหรือรูปตัวอย่าง แล้วลองจัดของได้เลย</p><Button onClick={() => setCreating(true)}>＋ สร้างห้องแรก</Button></div>}
              </div>
            </section>}

            {selected && (
              <section className={selected.scene ? styles.habitatWorkspace : styles.editorPanel}>
                {selected.scene ? (
                  <HabitatEditor key={selected.project.id} projectId={selected.project.id}>
                    <div className={styles.projectToolbar} lang="th">
                      <button onClick={closeProject}>← โปรเจกต์ของฉัน</button>
                      <div>
                        <h2>{selected.project.name}</h2>
                        <p>จัดห้องในแบบของคุณ · บันทึกในเบราว์เซอร์นี้</p>
                      </div>
                    </div>
                  </HabitatEditor>
                ) : (
                  <>
                    <Button variant="secondary" onClick={closeProject}>← โปรเจกต์ของฉัน</Button>
                    <h2>{selected.project.name}</h2>
                    <MockPhoto key={selected.project.id} projectId={selected.project.id} onReady={() => {
                      void openProject(selected.project.id).then(refresh)
                        .catch(() => setError("โหลดรายการโปรเจกต์ไม่ได้"));
                    }} />
                    <p>หรือระบุขนาดเพื่อสร้างห้องในโปรเจกต์นี้</p>
                    <form className="create" onSubmit={createRoom}>
                      <div className="dimensions">
                        <TextField label="กว้าง" suffix="ม." type="number" required min="0.01" max="10000" step="0.01" value={roomWidth} onChange={event => setRoomWidth(event.target.value)} />
                        <TextField label="ยาว" suffix="ม." type="number" required min="0.01" max="10000" step="0.01" value={roomLength} onChange={event => setRoomLength(event.target.value)} />
                        <TextField label="สูง" suffix="ม." type="number" required min="0.01" max="10000" step="0.01" value={roomHeight} onChange={event => setRoomHeight(event.target.value)} />
                      </div>
                      <Button type="submit" className={styles.formSubmit} disabled={busy}>{busy ? "กำลังสร้างห้อง…" : "สร้างห้องในโปรเจกต์นี้"}</Button>
                    </form>
                  </>
                )}
              </section>
            )}

            {creating && !selected && (
              <section className={styles.createFlow} aria-labelledby="new-room">
                <div className={styles.sectionHeading}>
                  <Button variant="secondary" onClick={method ? () => setMethod(null) : closeProject}>← ย้อนกลับ</Button>
                  <ol className={styles.flowSteps} aria-label="ขั้นตอน">
                    <li aria-current={method ? undefined : "step"}>วิธีสร้าง</li>
                    <li aria-current={method ? "step" : undefined}>ข้อมูลห้อง</li>
                  </ol>
                </div>
                {!method ? (
                  <>
                    <h1 id="new-room">สร้างห้องใหม่</h1>
                    <div className={styles.methodGrid}>
                      <button className={styles.methodCard} onClick={() => setMethod("photo")}>
                        <span aria-hidden="true">▧</span>
                        <strong>จากรูปห้องตัวอย่าง</strong>
                        <small>ใช้รูปที่เตรียมไว้เพื่อทดลองสร้างห้อง 3D จำลอง</small>
                      </button>
                      <button className={styles.methodCard} onClick={() => setMethod("size")}>
                        <span aria-hidden="true">▱</span>
                        <strong>จากขนาดห้อง</strong>
                        <small>ระบุความกว้าง ความยาว และความสูงของห้องสี่เหลี่ยม</small>
                      </button>
                    </div>
                  </>
                ) : (
                  <div className={styles.setup}>
                    <section className={styles.panel}>
                      <h1 id="new-room">{method === "size" ? "ขนาดห้อง" : "เริ่มจากรูปห้องตัวอย่าง"}</h1>
                      <form onSubmit={method === "size" ? createProject : event => {
                        event.preventDefault();
                        if (name.trim()) void createPhotoProject();
                      }}>
                        <TextField label="ชื่อโปรเจกต์" required maxLength={255} value={name} onChange={event => setName(event.target.value)} placeholder="เช่น ห้องนั่งเล่นของฉัน" />
                        {method === "size" && <div className="dimensions">
                          <TextField label="กว้าง" suffix="ม." type="number" required min="0.01" max="10000" step="0.01" value={width} onChange={event => setWidth(event.target.value)} />
                          <TextField label="ยาว" suffix="ม." type="number" required min="0.01" max="10000" step="0.01" value={length} onChange={event => setLength(event.target.value)} />
                          <TextField label="สูง" suffix="ม." type="number" required min="0.01" max="10000" step="0.01" value={height} onChange={event => setHeight(event.target.value)} />
                        </div>}
                        <Button type="submit" className={styles.formSubmit} disabled={busy || !name.trim()}>
                          {busy ? "กำลังสร้าง…" : method === "size" ? "สร้างห้อง" : "ไปที่รูปห้องตัวอย่าง"}
                        </Button>
                      </form>
                    </section>
                    <Image className={styles.heroImage} src="/hongchan-room.png" width={960} height={720} alt="ตัวอย่างห้องที่จัดแล้ว" />
                  </div>
                )}
              </section>
            )}
            {!creating && !selected && products.length > 0 && <ProductCatalog products={products} category={category} setCategory={setCategory} style={style} setStyle={setStyle} />}
          </>
        ) : <Landing />}
      </main>
    </div>
  );
}
