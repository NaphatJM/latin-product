"use client";

import { useEffect, useState } from "react";
import { apiRequest } from "@/lib/api";
import styles from "../hongchan.module.css";

type Job = { id: string; status: string; scene_id: string | null; progress: number | null };
type Upload = { id: string; upload_url: string; required_headers: Record<string, string> };

function post(body: object, headers: Record<string, string> = {}) {
  return { method: "POST", headers: { "Content-Type": "application/json", ...headers }, body: JSON.stringify(body) };
}

export function MockPhoto({ projectId, onReady }: { projectId: string; onReady: (sceneId: string) => void }) {
  const [checking, setChecking] = useState(true);
  const [job, setJob] = useState<Job | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [pollingPaused, setPollingPaused] = useState(false);
  const active = job && !["SUCCEEDED", "FAILED", "CANCELLED"].includes(job.status);

  useEffect(() => {
    const controller = new AbortController();
    apiRequest<{ items: Job[] }>(`/projects/${projectId}/jobs/?limit=1`, { signal: controller.signal })
      .then(({ items }) => setJob(items[0] ?? null))
      .catch(() => {
        if (!controller.signal.aborted) setError("ตรวจสอบสถานะห้องไม่ได้ กรุณาลองเปิดโปรเจกต์อีกครั้ง");
      })
      .finally(() => { if (!controller.signal.aborted) setChecking(false); });
    return () => controller.abort();
  }, [projectId]);

  useEffect(() => {
    if (!active || pollingPaused) return;
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const next = await apiRequest<Job>(`/jobs/${job.id}/`, { signal: controller.signal });
        setJob(next);
      } catch {
        if (!controller.signal.aborted) setPollingPaused(true);
      }
    }, 2000);
    return () => { clearTimeout(timer); controller.abort(); };
  }, [active, job, pollingPaused]);

  async function start() {
    setBusy(true);
    setError("");
    try {
      const reference = await fetch("/api/v1/mock-photo/reference/");
      if (!reference.ok) throw new Error("Fixture unavailable");
      const image = await reference.blob();
      const upload = await apiRequest<Upload>("/uploads/", post({
        project_id: projectId, media_type: "image/png", bytes: image.size,
      }));
      const response = await fetch(upload.upload_url, {
        method: "PUT",
        headers: { "Content-Type": upload.required_headers["Content-Type"] },
        body: image,
      });
      if (!response.ok) throw new Error("Upload failed");
      const asset = await apiRequest<{ asset_id: string }>(`/uploads/${upload.id}/complete/`, { method: "POST" });
      setJob(await apiRequest<Job>(`/projects/${projectId}/jobs/`, post(
        { source_asset_id: asset.asset_id }, { "Idempotency-Key": crypto.randomUUID() },
      )));
    } catch {
      setError("เริ่มสร้างห้องจำลองไม่ได้ กรุณาลองอีกครั้ง");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className={styles.photoFlow}>
      <h2>{active ? "กำลังสร้างห้องจำลอง" : "เริ่มจากรูปห้องตัวอย่าง"}</h2>
      <div className={styles.photoStage}>
        <span className={styles.photoIcon} aria-hidden="true">{active ? "◷" : "↑"}</span>
        <p>{active ? "กำลังประมวลผลรูปตัวอย่าง" : "ใช้รูปห้องตัวอย่างเพื่อทดลองสร้างห้อง 3D"}</p>
        {!active && !job?.scene_id && <button className={styles.outline} disabled={busy || checking} onClick={() => void start()}>ใช้รูปตัวอย่าง</button>}
      </div>
      {checking && <p role="status">กำลังตรวจสอบสถานะ…</p>}
      {busy && <p role="status">กำลังอัปโหลดรูปตัวอย่าง…</p>}
      {active && <progress className={styles.progress} aria-label="ความคืบหน้า" max={100} value={job.progress ?? undefined} />}
      {active && <p role="status">{job.progress === null ? "กำลังประมวลผล…" : `ประมวลผลแล้ว ${job.progress}%`}</p>}
      {(job?.status === "FAILED" || job?.status === "CANCELLED") && <p role="alert">การสร้างห้องจำลองหยุดลง ลองเริ่มใหม่ได้</p>}
      {error && <p role="alert">{error}</p>}
      {pollingPaused && <button className={styles.outline} onClick={() => setPollingPaused(false)}>เชื่อมต่ออีกครั้ง</button>}
      {job?.scene_id && <button className={styles.action} onClick={() => onReady(job.scene_id!)}>เปิดห้องจำลอง</button>}
    </section>
  );
}
