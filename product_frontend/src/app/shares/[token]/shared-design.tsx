"use client";

import { useEffect, useState, type ComponentProps } from "react";
import Link from "next/link";
import { apiRequest, ApiError } from "@/lib/api";
import { SharedRoom } from "../../_components/scene-editor";
import { BrandLogo } from "../../_components/brand-logo";
import { Button, buttonClass } from "../../_components/ui";
import styles from "../../hongchan.module.css";

type Source = { seller: string; product_url: string | null; shop_contact: string | null };
type Design = ComponentProps<typeof SharedRoom>["scene"] & {
  title: string;
  products: { variant_id: string; name: string; quantity: number; current_sources: Source[] }[];
};

export function SharedDesign({ token }: { token: string }) {
  const path = `/shares/${encodeURIComponent(token)}/`;
  const [design, setDesign] = useState<Design | null>(null);
  const [error, setError] = useState("");
  const [copying, setCopying] = useState(false);
  const [requiresLogin, setRequiresLogin] = useState(false);
  const [copied, setCopied] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    apiRequest<Design>(path, { signal: controller.signal }).then(setDesign).catch(() => {
      if (!controller.signal.aborted) setError("เปิดห้องที่แชร์ไม่ได้ ลิงก์อาจถูกยกเลิกแล้ว");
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

  return <div className={styles.site}>
    <header className={styles.siteHeader}><div className={styles.headerInner}>
      <BrandLogo />
      <span>ห้องที่แชร์ · ดูอย่างเดียว</span>
    </div></header>
    <main className={styles.content}>
      {error && <p role="alert">{error}</p>}
      {!design && !error && <p role="status">กำลังโหลดห้อง…</p>}
      {design && <section className={styles.editorPanel}>
        <div className={styles.sectionHeading}>
          <h1>{design.title}</h1>
          {copied ? <Link className={buttonClass()} href="/">ไปที่โปรเจกต์ของฉัน</Link>
            : requiresLogin ? <Link className={buttonClass()} href="/signin/">เข้าสู่ระบบเพื่อคัดลอก</Link>
            : <Button disabled={copying} onClick={() => void copy()}>คัดลอกห้อง</Button>}
        </div>
        <div className={styles.shareLayout}>
          <SharedRoom scene={design} />
          <aside className={styles.panel}><h2>สินค้าในห้อง</h2>
        {!design.products.length && <p>ยังไม่มีสินค้าในห้องนี้</p>}
        {design.products.map(product => <article className="product" key={product.variant_id}>
          <div>
            <strong>{product.name}</strong><small>{product.quantity} ชิ้น</small>
            {product.current_sources.map((source, index) => <p key={index}>
              {source.product_url ? <a href={source.product_url} rel="noreferrer" target="_blank">{source.seller} ↗</a> : source.seller}
              {source.shop_contact && <> · {source.shop_contact}</>}
            </p>)}
          </div>
        </article>)}
          </aside>
        </div>
      </section>}
    </main>
  </div>;
}
