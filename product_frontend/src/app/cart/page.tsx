"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { apiRequest, ApiError } from "@/lib/api";
import { BrandLogo } from "../_components/brand-logo";
import { Button, buttonClass } from "../_components/ui";
import styles from "../hongchan.module.css";

type Price = { amount: string; currency: string };
type Line = { variant_id: string; name: string; quantity: number; subtotal: Price | null };
type Summary = { id: string; items: Line[]; total: Price | null };
type Cart = Summary & { version: string; can_checkout: boolean };

function format(price: Price | null) {
  return price ? Number(price.amount).toLocaleString("th-TH", { style: "currency", currency: price.currency }) : "—";
}

export default function CartPage() {
  const [cart, setCart] = useState<Cart | null>(null);
  const [receipt, setReceipt] = useState<Summary | null>(null);
  const [attempt, setAttempt] = useState<{ version: string; key: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    apiRequest<Cart>("/cart/", { signal: controller.signal }).then(setCart).catch(() => {
      if (!controller.signal.aborted) setError("เปิดตะกร้าไม่ได้ กรุณาเข้าสู่ระบบแล้วลองอีกครั้ง");
    });
    return () => controller.abort();
  }, []);

  async function remove(line: Line) {
    setBusy(true);
    setError("");
    try {
      setCart(await apiRequest<Cart>(`/cart/items/${line.variant_id}/`, {
        method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ quantity: 0 }),
      }));
      setAttempt(null);
    } catch {
      setError("นำสินค้าออกไม่ได้ กรุณาลองอีกครั้ง");
    } finally {
      setBusy(false);
    }
  }

  async function confirm() {
    if (!cart) return;
    const current = attempt ?? { version: cart.version, key: crypto.randomUUID() };
    setAttempt(current);
    setBusy(true);
    setError("");
    try {
      setReceipt(await apiRequest<Summary>("/cart/checkout/", {
        method: "POST", headers: { "Content-Type": "application/json", "Idempotency-Key": current.key },
        body: JSON.stringify({ version: current.version }),
      }));
    } catch (failure) {
      if (failure instanceof ApiError && failure.status === 409) {
        setAttempt(null);
        setCart(null);
        try {
          setCart(await apiRequest<Cart>("/cart/"));
          setError("ตะกร้ามีการเปลี่ยนแปลง กรุณาตรวจสอบยอดอีกครั้ง");
        } catch {
          setError("โหลดตะกร้าล่าสุดไม่ได้ กรุณารีเฟรชหน้า");
        }
      } else {
        setError("ยืนยันไม่สำเร็จ กรุณาลองอีกครั้ง");
      }
    } finally {
      setBusy(false);
    }
  }

  const summary = receipt ?? cart;
  return (
    <div className={styles.site}>
      <header className={styles.siteHeader}><div className={styles.headerInner}>
        <BrandLogo />
        <Link className={buttonClass("secondary")} href="/">โปรเจกต์ของฉัน</Link>
      </div></header>
      <main className={styles.content}>
        <section className={receipt ? styles.checkoutReceipt : styles.checkout}>
          <h1>{receipt ? "ชำระเงินจำลองสำเร็จ" : "สรุปตะกร้า"}</h1>
          <p>รายการสาธิต ไม่มีการเรียกเก็บเงินหรือส่งคำสั่งซื้อให้ร้านค้า</p>
          {error && <p role="alert">{error}</p>}
          {!summary && !error && <p role="status">กำลังโหลด…</p>}
          {summary && <div className={styles.checkoutLayout}>
            <section className={styles.panel} aria-label="รายการสินค้า">
              <h2>{receipt ? "รายการที่ชำระแล้ว" : "สินค้าในตะกร้า"}</h2>
              {receipt && <p>เลขที่ยืนยัน {receipt.id}</p>}
              {summary.items.length === 0 && <p>ตะกร้ายังว่าง</p>}
              {summary.items.map(line => <article className={styles.cartLine} key={line.variant_id}>
                <div><strong>{line.name}</strong><small>จำนวน {line.quantity}</small></div>
                <span>{format(line.subtotal)}</span>
                {!receipt && <Button variant="secondary" size="sm" disabled={busy || Boolean(attempt)} onClick={() => void remove(line)}>นำออก</Button>}
              </article>)}
            </section>
            <aside className={styles.panel} aria-label="ยอดชำระ">
              <h2>สรุปยอด</h2>
              <div className={styles.cartTotal}><span>รวมทั้งหมด</span><strong>{format(summary.total)}</strong></div>
              {receipt ? <Link className={buttonClass("primary", "md", styles.panelCta)} href="/">กลับไปที่โปรเจกต์ของฉัน</Link>
                : <Button className={styles.panelCta} disabled={busy || !cart?.can_checkout} onClick={() => void confirm()}>
                  {busy ? "กำลังดำเนินการ…" : "ยืนยันการชำระเงินจำลอง"}
                </Button>}
            </aside>
          </div>}
        </section>
      </main>
    </div>
  );
}
