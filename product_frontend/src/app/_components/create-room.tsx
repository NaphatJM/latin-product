"use client";

import { useEffect, useRef, useState } from "react";
import { apiRequest, ApiError } from "@/lib/api";
import { baht, setBudget } from "@/lib/budget";
import { Icon } from "./icons";
import { Alert, Button, Chip, FlowBar, RadioCard, TextField } from "./ui";
import styles from "./create-room.module.css";

export type Project = { id: string; name: string; current_scene_id: string | null; updated_at: string };
type Job = { id: string; status: string; scene_id: string | null; progress: number | null };
type Upload = { id: string; upload_url: string; required_headers: Record<string, string> };
type Template = { id: string; title: string; style: string; room_type: string };
type SceneRoom = { manifest: { room: { footprint: number[][]; height: number } } };
type Stage = "method" | "size" | "template" | "photo" | "budget";

const ACCEPT = ["image/jpeg", "image/png", "image/webp"];
const MAX_BYTES = 10 * 1024 * 1024;
const FINISHED = ["SUCCEEDED", "FAILED", "CANCELLED"];
const BUDGETS = [10000, 15000, 30000];
const json = (body: object, headers: Record<string, string> = {}) =>
  ({ method: "POST", headers: { "Content-Type": "application/json", ...headers }, body: JSON.stringify(body) });

/**
 * Create-room flow from Figma N2 (method), N3 (size), N4 (template), P04-P05b (photo) and P06 (size and budget).
 * With `project`, resumes a project that has no room yet.
 */
export function CreateRoom({ project: initial, onCancel, onOpen }:
  { project: Project | null; onCancel: () => void; onOpen: (projectId: string) => Promise<void> }) {
  const [project, setProject] = useState(initial);
  const [stage, setStage] = useState<Stage>("method");
  const [method, setMethod] = useState<"photo" | "size" | "template">("photo");
  const [name, setName] = useState(initial?.name ?? "");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function ensureProject() {
    if (project) return project;
    const created = await apiRequest<Project>("/projects/", json({ name: name.trim() || "ห้องใหม่" }));
    setProject(created);
    return created;
  }

  async function enter(projectId: string, budget: number | null) {
    setBudget(projectId, budget);
    await onOpen(projectId);
  }

  const photoFlow = stage === "photo" || stage === "budget";
  const steps = photoFlow ? ["รูปห้อง", "ขนาดและงบ"] : ["วิธีสร้าง", "ข้อมูลห้อง", "ขนาดและงบ"];
  const current = stage === "method" ? 0 : stage === "budget" ? 1 : photoFlow ? 0 : 1;
  const back = () => (stage === "method" || stage === "budget" ? onCancel() : setStage("method"));

  return (
    <div className={styles.flow}>
      <FlowBar title="สร้างห้องใหม่" backLabel={stage === "method" ? "กลับไปที่โปรเจกต์ของฉัน" : "ย้อนกลับ"}
        onBack={back} steps={steps} current={current} />
      <main id="main" className={styles.body}>
        {error && <Alert tone="danger" title={error} className={styles.error} />}
        {stage === "method" && (
          <form className={styles.method} onSubmit={event => { event.preventDefault(); setError(""); setStage(method); }}>
            <h1>จะเริ่ม hong จากอะไรดี</h1>
            {!initial && <TextField label="ชื่อห้อง" maxLength={255} value={name} onChange={event => setName(event.target.value)} placeholder="เช่น คอนโดใหม่ อโศก" />}
            <fieldset className={styles.methods}>
              <legend className={styles.legend}>วิธีสร้างห้อง</legend>
              <RadioCard name="method" icon="image" title="จากรูปห้อง" subtitle="ถ่ายรูปห้องจริง แล้วระบบสร้าง 3D ให้"
                checked={method === "photo"} onChange={() => setMethod("photo")} />
              <RadioCard name="method" icon="ruler" title="จากขนาดห้อง" subtitle="ใส่กว้าง ยาว สูง แล้วเลือกรูปทรงห้องเอง"
                checked={method === "size"} onChange={() => setMethod("size")} />
              {!initial && <RadioCard name="method" icon="grid" title="จากเทมเพลต" subtitle="หยิบห้องที่จัดไว้แล้วมาปรับต่อ"
                checked={method === "template"} onChange={() => setMethod("template")} />}
            </fieldset>
            <Button type="submit" className={styles.next}>ถัดไป</Button>
          </form>
        )}
        {stage === "size" && <SizeStep busy={busy} onSubmit={async (room, budget) => {
          setBusy(true); setError("");
          try {
            const target = await ensureProject();
            await apiRequest(`/projects/${target.id}/manual-scene/`, json(room));
            await enter(target.id, budget);
          } catch (e) {
            setError(e instanceof ApiError && e.status === 409 ? "โปรเจกต์นี้มีห้องแล้ว ลองเปิดจากโปรเจกต์ของฉัน" : "สร้างห้องไม่สำเร็จ ตรวจขนาดห้องแล้วลองอีกครั้ง");
          } finally { setBusy(false); }
        }} />}
        {stage === "template" && <TemplateStep busy={busy} onUse={async template => {
          setBusy(true); setError("");
          try {
            const copied = await apiRequest<Project>(`/templates/${template.id}/copy/`, json(name.trim() ? { name: name.trim() } : {}));
            await enter(copied.id, null);
          } catch (e) {
            setError(e instanceof ApiError && e.status === 429 ? "สร้างโปรเจกต์ถึงขีดจำกัดแล้ว" : "ใช้เทมเพลตนี้ไม่สำเร็จ ลองอีกครั้ง");
          } finally { setBusy(false); }
        }} />}
        {stage === "photo" && <PhotoStep projectId={project?.id ?? null} ensureProject={ensureProject}
          onManual={() => { setError(""); setStage("size"); }}
          onDone={() => setStage("budget")} />}
        {stage === "budget" && project && <BudgetStep project={project} busy={busy}
          onSubmit={async budget => { setBusy(true); try { await enter(project.id, budget); } finally { setBusy(false); } }} />}
      </main>
    </div>
  );
}

function numberOrNull(value: string) {
  const number = Number(value.replace(/,/g, ""));
  return value.trim() && Number.isFinite(number) && number > 0 ? number : null;
}

function BudgetField({ value, onChange, chips }: { value: string; onChange: (value: string) => void; chips?: boolean }) {
  return (
    <div className={styles.budget}>
      <TextField label="งบทั้งห้อง" prefix="฿" inputMode="numeric" value={value} placeholder="ไม่ตั้งงบ"
        onChange={event => onChange(event.target.value.replace(/[^\d,]/g, ""))} helper="ไว้เช็กว่าของที่วางเกินงบหรือยัง เปลี่ยนทีหลังได้" />
      {chips && <div className={styles.chips}>
        {BUDGETS.map(amount => <Chip key={amount} selected={numberOrNull(value) === amount} onClick={() => onChange(amount.toLocaleString("th-TH"))}>{baht(amount)}</Chip>)}
        <Chip selected={!value.trim()} onClick={() => onChange("")}>ไม่ตั้งงบ</Chip>
      </div>}
    </div>
  );
}

// N3: room shape, dimensions in centimetres (the API takes metres) and budget.
function SizeStep({ busy, onSubmit }: { busy: boolean; onSubmit: (room: object, budget: number | null) => Promise<void> }) {
  const [shape, setShape] = useState<"rectangle" | "l_shape">("rectangle");
  const [size, setSize] = useState({ width: "400", length: "500", height: "260", extraWidth: "180", extraLength: "140" });
  const [budget, setBudgetValue] = useState("15,000");
  const set = (key: keyof typeof size) => (event: React.ChangeEvent<HTMLInputElement>) => setSize({ ...size, [key]: event.target.value });
  const cm = (key: keyof typeof size) => numberOrNull(size[key]) ?? 0;
  const tooWide = shape === "l_shape" && cm("extraWidth") >= cm("width");
  const field = { type: "number", required: true, min: 1, max: 100000, step: 1, suffix: "ซม." } as const;

  function submit(event: React.FormEvent) {
    event.preventDefault();
    if (tooWide) return;
    const m = (key: keyof typeof size) => cm(key) / 100;
    // Figma describes an L room as a main rectangle plus a narrower extension below it; the API takes the overall box minus a cut-out.
    const room = shape === "rectangle"
      ? { shape, width: m("width"), length: m("length"), height: m("height") }
      : { shape, width: m("width"), length: m("length") + m("extraLength"), height: m("height"),
          cutout_width: m("width") - m("extraWidth"), cutout_length: m("extraLength") };
    void onSubmit(room, numberOrNull(budget));
  }

  return (
    <div className={styles.split}>
      <figure className={styles.preview}>
        <RoomPlan shape={shape} width={cm("width")} length={cm("length")} extraWidth={cm("extraWidth")} extraLength={cm("extraLength")} />
        <figcaption>{shape === "rectangle" ? "แปลนห้องสี่เหลี่ยม (มุมมองด้านบน)" : "แปลนห้องตัว L (มุมมองด้านบน)"}</figcaption>
      </figure>
      <form className={styles.form} onSubmit={submit}>
        <h1>รูปทรงและขนาดห้อง</h1>
        <fieldset className={styles.shapes}>
          <legend className={styles.legend}>รูปทรงห้อง</legend>
          {(["rectangle", "l_shape"] as const).map(value => (
            <label key={value} className={styles.shape}>
              <input type="radio" name="shape" checked={shape === value} onChange={() => setShape(value)} />
              <span className={styles.shapeIcon} data-shape={value} aria-hidden="true" />
              {value === "rectangle" ? "สี่เหลี่ยม" : "ตัว L"}
            </label>
          ))}
        </fieldset>
        <div className={styles.row3}>
          <TextField label="กว้าง" {...field} value={size.width} onChange={set("width")} />
          <TextField label="ยาว" {...field} value={size.length} onChange={set("length")} />
          <TextField label="สูง" {...field} value={size.height} onChange={set("height")} />
        </div>
        {shape === "l_shape" && <div className={styles.row2}>
          <TextField label="ส่วนที่ยื่น กว้าง" {...field} value={size.extraWidth} onChange={set("extraWidth")}
            error={tooWide ? "ต้องแคบกว่าความกว้างห้อง" : undefined} />
          <TextField label="ส่วนที่ยื่น ยาว" {...field} value={size.extraLength} onChange={set("extraLength")} />
        </div>}
        <BudgetField value={budget} onChange={setBudgetValue} />
        <Button type="submit" className={styles.wide} disabled={busy || tooWide}>{busy ? "กำลังสร้างห้อง…" : "เข้าห้อง"}</Button>
      </form>
    </div>
  );
}

function RoomPlan({ shape, width, length, extraWidth, extraLength }: { shape: string; width: number; length: number; extraWidth: number; extraLength: number }) {
  const l = shape === "l_shape";
  const total = Math.max(length + (l ? extraLength : 0), 1);
  const scale = 300 / Math.max(width, total, 1);
  return (
    <svg viewBox="-10 -10 320 320" role="img" aria-label="แปลนห้อง">
      <rect className={styles.planRoom} width={width * scale} height={length * scale} />
      {l && <rect className={styles.planRoom} y={length * scale} width={Math.min(extraWidth, width) * scale} height={extraLength * scale} />}
    </svg>
  );
}

// N4: template gallery filtered by room type and style.
function TemplateStep({ busy, onUse }: { busy: boolean; onUse: (template: Template) => Promise<void> }) {
  const [templates, setTemplates] = useState<Template[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [roomType, setRoomType] = useState("");
  const [style, setStyle] = useState("");
  useEffect(() => {
    apiRequest<{ items: Template[] }>("/templates/?limit=100").then(page => setTemplates(page.items)).catch(() => setFailed(true));
  }, []);
  const roomTypes = [...new Set(templates?.map(t => t.room_type).filter(Boolean))];
  const stylesList = [...new Set(templates?.map(t => t.style).filter(Boolean))];
  const visible = templates?.filter(t => (!roomType || t.room_type === roomType) && (!style || t.style === style)) ?? [];
  return (
    <section className={styles.templates}>
      <h1>เลือกเทมเพลต</h1>
      {templates && templates.length > 0 && <div className={styles.filters}>
        <span>ประเภท</span>
        <Chip selected={!roomType} onClick={() => setRoomType("")}>ทั้งหมด</Chip>
        {roomTypes.map(value => <Chip key={value} selected={roomType === value} onClick={() => setRoomType(value)}>{value}</Chip>)}
        {stylesList.length > 0 && <span>สไตล์</span>}
        {stylesList.map(value => <Chip key={value} selected={style === value} onClick={() => setStyle(style === value ? "" : value)}>{value}</Chip>)}
      </div>}
      {failed && <Alert tone="danger" title="โหลดเทมเพลตไม่ได้">ลองเปิดหน้านี้อีกครั้ง</Alert>}
      {!templates && !failed && <p role="status">กำลังโหลดเทมเพลต…</p>}
      {templates?.length === 0 && <p>ยังไม่มีเทมเพลตให้เลือก</p>}
      <div className={styles.templateGrid}>
        {visible.map(template => (
          <article key={template.id} className={styles.templateCard}>
            <div className={styles.cover} aria-hidden="true">ภาพห้องเทมเพลต</div>
            <strong>{template.title}</strong>
            <small>{[template.room_type, template.style].filter(Boolean).join(" · ")}</small>
            <Button variant="secondary" size="sm" disabled={busy} onClick={() => void onUse(template)}>ใช้เทมเพลตนี้</Button>
          </article>
        ))}
      </div>
    </section>
  );
}

// P04-P05b: upload a room photo, follow the job, handle failure.
function PhotoStep({ projectId, ensureProject, onManual, onDone }:
  { projectId: string | null; ensureProject: () => Promise<Project>; onManual: () => void; onDone: () => void }) {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState("");
  const [fileError, setFileError] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [job, setJob] = useState<Job | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [paused, setPaused] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  const active = job && !FINISHED.includes(job.status);
  const failed = job && (job.status === "FAILED" || job.status === "CANCELLED");

  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview); }, [preview]);
  // Resume the latest job when reopening a project that is still being built.
  useEffect(() => {
    if (!projectId) return;
    apiRequest<{ items: Job[] }>(`/projects/${projectId}/jobs/?limit=1`).then(({ items }) => {
      if (items[0] && !FINISHED.includes(items[0].status)) setJob(items[0]);
    }).catch(() => undefined);
  }, [projectId]);
  useEffect(() => {
    if (job?.status === "SUCCEEDED" && job.scene_id) onDone();
  }, [job, onDone]);
  useEffect(() => {
    if (!active || paused) return;
    const timer = setTimeout(() => {
      apiRequest<Job>(`/jobs/${job.id}/`).then(setJob).catch(() => setPaused(true));
    }, 2000);
    return () => clearTimeout(timer);
  }, [active, job, paused]);

  function choose(next: File | undefined) {
    if (!next) return;
    const ok = ACCEPT.includes(next.type) && next.size <= MAX_BYTES;
    setFileError(!ok);
    setFile(ok ? next : null);
    setPreview(ok ? URL.createObjectURL(next) : "");
  }

  async function start(image: Blob) {
    setBusy(true); setError("");
    try {
      const target = await ensureProject();
      const upload = await apiRequest<Upload>("/uploads/", json({ project_id: target.id, media_type: image.type, bytes: image.size }));
      const put = await fetch(upload.upload_url, { method: "PUT", headers: { "Content-Type": upload.required_headers["Content-Type"] }, body: image });
      if (!put.ok) throw new Error("Upload failed");
      const asset = await apiRequest<{ asset_id: string }>(`/uploads/${upload.id}/complete/`, { method: "POST" });
      setJob(await apiRequest<Job>(`/projects/${target.id}/jobs/`, json({ source_asset_id: asset.asset_id }, { "Idempotency-Key": crypto.randomUUID() })));
    } catch {
      setError("อัปโหลดรูปไม่สำเร็จ ลองอีกครั้ง");
    } finally { setBusy(false); }
  }

  async function startSample() {
    const response = await fetch("/api/v1/mock-photo/reference/");
    if (!response.ok) { setError("โหลดรูปตัวอย่างไม่ได้"); return; }
    const blob = await response.blob();
    setPreview(URL.createObjectURL(blob));
    await start(blob);
  }

  async function cancel() {
    if (!job) return;
    try { setJob(await apiRequest<Job>(`/jobs/${job.id}/cancel/`, { method: "POST" })); }
    catch { setError("ยกเลิกไม่สำเร็จ"); }
  }

  if (failed) return (
    <section className={styles.card}>
      <span className={styles.badgeDanger}><Icon name="warning" size={28} /></span>
      <h1>{job.status === "CANCELLED" ? "ยกเลิกการสร้างห้องแล้ว" : "สร้างห้องจากรูปนี้ไม่ได้"}</h1>
      <p>{job.status === "CANCELLED" ? "เลือกรูปใหม่ หรือใส่ขนาดห้องเองก็ได้" : "รูปอาจมืดไปหน่อย หรือเห็นผนังแค่ด้านเดียว เลยวัดขนาดห้องไม่ได้"}</p>
      <ul className={styles.tips}>
        <li>เปิดไฟหรือถ่ายตอนกลางวัน</li>
        <li>ถอยไปยืนมุมห้อง ให้เห็นผนัง 2 ด้าน</li>
        <li>ถือกล้องระดับอก ไม่ก้มหรือเงย</li>
      </ul>
      <Button onClick={() => { setJob(null); setFile(null); setPreview(""); }}>ลองรูปใหม่</Button>
      <Button variant="secondary" onClick={onManual}>ใส่ขนาดห้องเอง</Button>
    </section>
  );

  if (active) {
    const progress = job.progress ?? 10;
    const steps = ["ตรวจรูปแล้ว", "กำลังหาว่าผนังกับพื้นอยู่ตรงไหน", "ขึ้นห้องเป็น 3D"];
    const step = progress < 34 ? 0 : progress < 67 ? 1 : 2;
    return (
      <section className={styles.card}>
        {preview ? <img className={styles.photo} src={preview} alt="รูปห้องที่อัปโหลด" /> : <div className={styles.cover} aria-hidden="true">รูปห้องของคุณ</div>}
        <h1>กำลังสร้าง hong ของคุณ</h1>
        <progress className={styles.progress} max={100} value={job.progress ?? undefined} aria-label="ความคืบหน้า" />
        <ol className={styles.checklist}>
          {steps.map((label, index) => (
            <li key={label} data-state={index < step ? "done" : index === step ? "current" : "upcoming"}>
              <Icon name={index < step ? "checkCircle" : index === step ? "refresh" : "cube"} />{label}
            </li>
          ))}
        </ol>
        <p>รอราว 30 วินาที จะปิดหน้านี้ไปก่อนก็ได้ ห้องจะไปรออยู่ในโปรเจกต์ ยกเลิกตอนนี้ไม่เสียสิทธิ์</p>
        {paused && <Alert tone="warning" title="เชื่อมต่อไม่ได้ชั่วคราว" action={<Button variant="secondary" size="sm" onClick={() => setPaused(false)}>ลองอีกครั้ง</Button>} />}
        <Button variant="secondary" size="sm" className={styles.end} onClick={() => void cancel()}>ยกเลิก</Button>
      </section>
    );
  }

  return (
    <section className={styles.upload}>
      <h1>อัปโหลดรูปห้อง</h1>
      {error && <Alert tone="danger" title={error} />}
      {file && preview ? (
        <div className={styles.uploaded}>
          <img src={preview} alt="รูปห้องที่เลือก" />
          <Button variant="secondary" size="sm" onClick={() => input.current?.click()}>เปลี่ยนรูป</Button>
        </div>
      ) : (
        <div className={styles.dropzone} data-state={fileError ? "error" : dragging ? "drag" : undefined}
          onDragOver={event => { event.preventDefault(); setDragging(true); }} onDragLeave={() => setDragging(false)}
          onDrop={event => { event.preventDefault(); setDragging(false); choose(event.dataTransfer.files[0]); }}>
          <span className={styles.dropIcon}><Icon name={fileError ? "warning" : "upload"} /></span>
          <strong>{fileError ? "อัปโหลดไม่ผ่าน" : "ลากรูปห้องมาวางตรงนี้"}</strong>
          <small>{fileError ? "ไฟล์ต้องเป็น JPG, PNG หรือ WEBP ขนาดไม่เกิน 10 MB" : "หรือกดเลือกไฟล์ JPG, PNG ขนาดไม่เกิน 10 MB"}</small>
          <Button variant="secondary" size="sm" onClick={() => input.current?.click()}>{fileError ? "เลือกรูปใหม่" : "เลือกไฟล์"}</Button>
        </div>
      )}
      <input ref={input} className={styles.hidden} type="file" accept={ACCEPT.join(",")} onChange={event => choose(event.target.files?.[0])} />
      <h2>ถ่ายแบบนี้ ห้องจะออกมาแม่นกว่า</h2>
      <ul className={styles.examples}>
        <li><span className={styles.cover} aria-hidden="true" /><Icon name="checkCircle" />เห็นผนัง 2 ด้านและพื้น</li>
        <li><span className={styles.cover} aria-hidden="true" /><Icon name="x" />มืดเกินไป</li>
        <li><span className={styles.cover} aria-hidden="true" /><Icon name="x" />ถ่ายใกล้เกินไป</li>
      </ul>
      <div className={styles.actions}>
        <Button variant="ghost" size="sm" disabled={busy} onClick={() => void startSample()}>ไม่มีรูป? ใช้รูปตัวอย่าง</Button>
        <Button disabled={!file || busy} onClick={() => file && void start(file)}>{busy ? "กำลังอัปโหลด…" : "สร้างห้อง 3D"}</Button>
      </div>
    </section>
  );
}

// P06: show the size the AI estimated and set the budget before entering the room.
function BudgetStep({ project, busy, onSubmit }: { project: Project; busy: boolean; onSubmit: (budget: number | null) => Promise<void> }) {
  const [budget, setBudgetValue] = useState("15,000");
  const [size, setSize] = useState<{ width: number; length: number; height: number } | null>(null);
  useEffect(() => {
    apiRequest<Project>(`/projects/${project.id}/`)
      .then(p => p.current_scene_id ? apiRequest<SceneRoom>(`/scenes/${p.current_scene_id}/`) : null)
      .then(scene => {
        if (!scene) return;
        const xs = scene.manifest.room.footprint.map(point => point[0]), ys = scene.manifest.room.footprint.map(point => point[1]);
        setSize({ width: Math.max(...xs) - Math.min(...xs), length: Math.max(...ys) - Math.min(...ys), height: scene.manifest.room.height });
      }).catch(() => undefined);
  }, [project.id]);
  const cm = (metres: number | undefined) => metres === undefined ? "" : String(Math.round(metres * 100));
  return (
    <div className={styles.split}>
      <div className={styles.cover} aria-hidden="true">ห้อง 3D จากรูปของคุณ</div>
      <form className={styles.form} onSubmit={event => { event.preventDefault(); void onSubmit(numberOrNull(budget)); }}>
        <h1>ขนาดห้องและงบ</h1>
        <Alert title="AI ประมาณขนาดให้แล้ว">ปรับตำแหน่งของในห้องได้เลยหลังเข้าห้อง</Alert>
        <div className={styles.row3}>
          <TextField label="กว้าง" suffix="ซม." value={cm(size?.width)} readOnly />
          <TextField label="ยาว" suffix="ซม." value={cm(size?.length)} readOnly />
          <TextField label="สูง" suffix="ซม." value={cm(size?.height)} readOnly />
        </div>
        <BudgetField value={budget} onChange={setBudgetValue} chips />
        <Button type="submit" className={styles.wide} disabled={busy}>เข้าห้อง</Button>
      </form>
    </div>
  );
}
