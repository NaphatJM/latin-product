"use client";

import { useEffect, useState, type ComponentProps } from "react";
import Link from "next/link";
import { apiRequest, ApiError } from "@/lib/api";
import { SharedRoom } from "../../_components/scene-editor";
import { BrandLogo } from "../../_components/brand-logo";
import { Icon } from "../../_components/icons";
import { Alert, Button, buttonClass } from "../../_components/ui";
import site from "../../hongchan.module.css";
import styles from "./share.module.css";

type Source = { seller: string; product_url: string | null; shop_contact: string | null };
type Design = ComponentProps<typeof SharedRoom>["scene"] & {
  title: string;
  products: { variant_id: string; name: string; quantity: number; current_sources: Source[] }[];
};

/** Figma L3 (view-only room) and N14 (link closed). */
export function SharedDesign({ token }: { token: string }) {
  const path = `/shares/${encodeURIComponent(token)}/`;
  const [design, setDesign] = useState<Design | null>(null);
  const [closed, setClosed] = useState(false);
  const [error, setError] = useState("");
  const [copying, setCopying] = useState(false);
  const [requiresLogin, setRequiresLogin] = useState(false);
  const [copied, setCopied] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    apiRequest<Design>(path, { signal: controller.signal }).then(setDesign).catch(() => {
      if (!controller.signal.aborted) setClosed(true);
    });
    return () => controller.abort();
  }, [path]);

  async function copy() {
    setCopying(true);
    setError("");
    try {
      await apiRequest(`${path}copy/`, { method: "POST" });
      setCopied(true);
    } catch (failure) {
      if (failure instanceof ApiError && failure.status === 401) setRequiresLogin(true);
      else setError("คัดลอกห้องไม่ได้ กรุณาลองอีกครั้ง");
    } finally {
      setCopying(false);
    }
  }

  const count = design?.products.reduce((sum, product) => sum + product.quantity, 0) ?? 0;
  return <div className={`${site.site} ${styles.page}`}>
    <header className={site.siteHeader}><div className={site.headerInner}>
      <BrandLogo />
      <nav className={site.siteNav} aria-label="เมนูหลัก">
        <Link className={buttonClass("secondary", "sm")} href="/">เริ่มจัดห้องฟรี</Link>
      </nav>
    </div></header>

    {closed && <main className={styles.closed}>
      <span className={styles.closedIcon}><Icon name="link" size={24} /></span>
      <h1>ลิงก์นี้ถูกปิดแล้ว</h1>
      <p>เจ้าของปิดการแชร์ไปแล้ว ลองขอลิงก์ใหม่จากเขาดู</p>
      <Link className={buttonClass()} href="/">ไปจัด hong ของคุณเองดีกว่า</Link>
    </main>}
    {!design && !closed && <p className={styles.loading} role="status">กำลังโหลดห้อง…</p>}

    {design && <main className={styles.layout}>
      <section className={styles.room} aria-label={`ห้อง ${design.title} แบบดูอย่างเดียว`}>
        <SharedRoom scene={design} />
      </section>
      <aside className={styles.list}>
        <h1>{design.title}</h1>
        <h2>ของในห้องนี้ {count} ชิ้น</h2>
        {!design.products.length && <p className={styles.muted}>ยังไม่มีของในห้องนี้</p>}
        <ul>
          {design.products.map(product => {
            const source = product.current_sources[0];
            return (
              <li key={product.variant_id}>
                <span className={styles.thumb} aria-hidden="true" />
                <div><strong>{product.name}{product.quantity > 1 && ` × ${product.quantity}`}</strong>
                  <small>{product.current_sources.map(s => s.seller).join(", ")}</small></div>
                {source?.product_url && <a className={styles.open} href={source.product_url} rel="noreferrer" target="_blank"
                  aria-label={`ดู ${product.name} ที่ ${source.seller}`} title={`ดูที่ ${source.seller}`}><Icon name="link" size={18} /></a>}
              </li>
            );
          })}
        </ul>
        <div className={styles.cta}>
          {error && <Alert tone="danger" title={error} />}
          {copied ? <Link className={buttonClass()} href="/">คัดลอกแล้ว ไปที่โปรเจกต์ของฉัน</Link>
            : requiresLogin ? <Link className={buttonClass()} href="/signin/">เข้าสู่ระบบเพื่อคัดลอกห้องนี้</Link>
            : <Button disabled={copying} onClick={() => void copy()}>{copying ? "กำลังคัดลอก…" : "อยากได้ hong แบบนี้บ้าง"}</Button>}
          <small>คัดลอกห้องนี้ไปแก้ต่อในบัญชีของคุณ ราคาอาจเปลี่ยนตามร้าน</small>
        </div>
      </aside>
    </main>}
  </div>;
}
