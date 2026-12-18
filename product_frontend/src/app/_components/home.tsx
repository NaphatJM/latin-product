"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { BrandLogo } from "./brand-logo";
import styles from "../hongchan.module.css";
import { apiRequest, ApiError } from "@/lib/api";
import { CreateRoom, type Project } from "./create-room";
import HabitatEditor from "./habitat-editor";
import { Landing } from "./landing";
import { Button, buttonClass } from "./ui";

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

export default function Home() {
  const [creating, setCreating] = useState(false);
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [projects, setProjects] = useState<Project[]>([]);
  const [selected, setSelected] = useState<{ project: Project; scene: Scene | null } | null>(null);

  const refresh = useCallback(async () => {
    setProjects(await allPages<Project>("/projects/"));
  }, []);
  function closeProject() {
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
  async function openProject(projectId: string) {
    setError("");
    try {
      const project = await apiRequest<Project>(`/projects/${projectId}/`);
      const scene = project.current_scene_id ? await apiRequest<Scene>(`/scenes/${project.current_scene_id}/`) : null;
      setSelected({ project, scene });
    }
    catch { setError("เปิดโปรเจกต์ไม่ได้ กรุณาลองอีกครั้ง"); }
  }
  async function logout() {
    try { await apiRequest("/auth/logout/", { method: "POST" }); setUser(null); setProjects([]); closeProject(); }
    catch { setError("ออกจากระบบไม่สำเร็จ กรุณาลองอีกครั้ง"); }
  }

  if (user && (creating || (selected && !selected.scene))) return (
    <div className={styles.site}>
      <CreateRoom key={selected?.project.id ?? "new"} project={selected?.project ?? null}
        onCancel={() => { closeProject(); void refresh().catch(() => undefined); }}
        onOpen={async projectId => { await refresh().catch(() => undefined); await openProject(projectId); setCreating(false); }} />
    </div>
  );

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
                ) : null}
              </section>
            )}
          </>
        ) : <Landing />}
      </main>
    </div>
  );
}
