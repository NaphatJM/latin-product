"use client";

import { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { apiRequest, ApiError } from "@/lib/api";
import { baht, getBudget } from "@/lib/budget";
import { Icon } from "../_components/icons";
import { Alert, Button, FlowBar, RadioCard, TextField } from "../_components/ui";
import styles from "./cart.module.css";

type Price = { amount: string; currency: string };
type Line = { variant_id: string; name: string; quantity: number; subtotal: Price | null };
type Summary = { id: string; items: Line[]; total: Price | null };
type Cart = Summary & { version: string; can_checkout: boolean };
type Product = { id: string; dimensions: { width: number; depth: number; height: number }; sources: { seller: string; product_url: string | null }[] };
type Stage = "summary" | "pay" | "done";

const amount = (price: Price | null) => price ? Number(price.amount) : 0;
const size = (p?: Product) => p ? `${Math.round(p.dimensions.width * 100)}×${Math.round(p.dimensions.depth * 100)}×${Math.round(p.dimensions.height * 100)} ซม.` : "";
const METHODS = [
  { value: "card", title: "บัตรเครดิต / เดบิต", subtitle: "Visa, Mastercard" },
  { value: "promptpay", title: "PromptPay", subtitle: "สแกนจ่ายผ่านแอปธนาคาร" },
  { value: "bank", title: "โอนผ่านแอปธนาคาร", subtitle: "ยืนยันในแอป" },
];

export default function CartPage() {
  return <Suspense><Checkout /></Suspense>;
}

/** Figma K1-K4 and N13 on the demo cart API. No money moves: checkout only records a confirmation. */
function Checkout() {
  const router = useRouter();
  const projectId = useSearchParams().get("project");
  const [stage, setStage] = useState<Stage>("summary");
  const [cart, setCart] = useState<Cart | null>(null);
  const [products, setProducts] = useState<Map<string, Product>>(new Map());
  const [projectName, setProjectName] = useState("");
  const [receipt, setReceipt] = useState<Summary | null>(null);
  const [attempt, setAttempt] = useState<{ version: string; key: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [changed, setChanged] = useState(false);
  const [payError, setPayError] = useState("");
  const [method, setMethod] = useState("card");
  const [agree, setAgree] = useState(false);
  const [address, setAddress] = useState({ name: "", phone: "", line: "", postcode: "" });
  const [budget] = useState(() => projectId ? getBudget(projectId) : null);

  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;
    apiRequest<Cart>("/cart/", { signal }).then(setCart).catch(() => { if (!signal.aborted) setError("เปิดสรุปห้องไม่ได้ กรุณาเข้าสู่ระบบแล้วลองอีกครั้ง"); });
    apiRequest<{ items: Product[] }>("/catalog/products/?limit=100", { signal }).then(page => setProducts(new Map(page.items.map(p => [p.id, p])))).catch(() => undefined);
    if (projectId) apiRequest<{ name: string }>(`/projects/${projectId}/`, { signal }).then(p => setProjectName(p.name)).catch(() => undefined);
    return () => controller.abort();
  }, [projectId]);

  async function remove(line: Line) {
    setBusy(true); setError("");
    try {
      setCart(await apiRequest<Cart>(`/cart/items/${line.variant_id}/`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ quantity: 0 }) }));
      setAttempt(null);
    } catch { setError("นำออกไม่ได้ กรุณาลองอีกครั้ง"); }
    finally { setBusy(false); }
  }

  async function pay(event: React.FormEvent) {
    event.preventDefault();
    if (!cart) return;
    const current = attempt ?? { version: cart.version, key: crypto.randomUUID() };
    setAttempt(current); setBusy(true); setPayError("");
    try {
      setReceipt(await apiRequest<Summary>("/cart/checkout/", {
        method: "POST", headers: { "Content-Type": "application/json", "Idempotency-Key": current.key },
        body: JSON.stringify({ version: current.version }),
      }));
      setStage("done");
    } catch (failure) {
      if (failure instanceof ApiError && failure.status === 409) {
        // N13: prices or stock moved; reload and send the user back to review.
        setAttempt(null);
        try { setCart(await apiRequest<Cart>("/cart/")); setChanged(true); setStage("summary"); }
        catch { setPayError("โหลดรายการล่าสุดไม่ได้ กรุณารีเฟรชหน้า"); }
      } else setPayError("ยังไม่มีการตัดเงิน ลองอีกครั้ง หรือเปลี่ยนวิธีจ่าย");
    } finally { setBusy(false); }
  }

  const lines = cart?.items ?? [];
  const total = amount(cart?.total ?? null);
  const count = lines.reduce((sum, line) => sum + line.quantity, 0);
  const groups = new Map<string, Line[]>();
  for (const line of lines) {
    const seller = products.get(line.variant_id)?.sources[0]?.seller ?? "ร้านอื่นๆ";
    groups.set(seller, [...(groups.get(seller) ?? []), line]);
  }
  const backToRoom = () => router.push(projectId ? `/?open=${projectId}` : "/");
  const back = () => stage === "pay" ? setStage("summary") : backToRoom();
  const title = { summary: "สรุปห้องนี้", pay: "ชำระเงิน", done: "สั่งซื้อแล้ว" }[stage];

  return (
    <div className={styles.page}>
      <FlowBar title={title} onBack={back} backLabel={stage === "pay" ? "กลับไปสรุปห้อง" : "กลับไปที่ห้อง"}
        steps={["สรุปห้อง", "ชำระเงิน", "เสร็จ"]} current={{ summary: 0, pay: 1, done: 2 }[stage]} />
      <main className={styles.body}>
        <p className={styles.demo}><Icon name="info" size={16} />ระบบสาธิต ไม่มีการเก็บเงินจริงหรือส่งคำสั่งซื้อให้ร้าน</p>
        {error && <Alert tone="danger" title={error} />}
        {!cart && !error && <p role="status">กำลังโหลด…</p>}

        {cart && stage === "summary" && <div className={styles.layout}>
          <section className={styles.main}>
            <div className={styles.heading}>
              <div><h1>{projectName || "สรุปห้อง"}</h1><p>{count} ชิ้นจาก {groups.size} ร้าน ชิ้นไหนยังไม่ซื้อ นำออกได้</p></div>
              <Button variant="secondary" size="sm" onClick={backToRoom}><Icon name="arrowLeft" size={16} />กลับไปแก้ห้อง</Button>
            </div>
            {changed && <Alert tone="warning" title="ก่อนจ่าย ราคาหรือสต็อกเปลี่ยน">ตรวจยอดใหม่ด้านล่างอีกครั้ง แล้วค่อยไปชำระเงิน</Alert>}
            {lines.length === 0 && <div className={styles.empty}><strong>ยังไม่มีของในสรุปห้อง</strong><span>กลับไปวางของในห้อง แล้วกด &quot;สรุปห้องนี้&quot;</span></div>}
            {[...groups].map(([seller, group]) => (
              <section key={seller} className={styles.store} aria-label={seller}>
                <header><strong>{seller}</strong><small>ร้านแจ้งค่าส่งและวันส่งหลังสั่งซื้อ</small></header>
                {group.map(line => (
                  <article key={line.variant_id} className={styles.line}>
                    <span className={styles.thumb} aria-hidden="true" />
                    <div><strong>{line.name}{line.quantity > 1 && ` × ${line.quantity}`}</strong><small>{size(products.get(line.variant_id))}</small></div>
                    <b>{line.subtotal ? baht(amount(line.subtotal)) : "ไม่มีราคา"}</b>
                    <Button variant="ghost" size="sm" disabled={busy} onClick={() => void remove(line)}>นำออก</Button>
                  </article>
                ))}
              </section>
            ))}
          </section>
          <Totals count={count} total={total} budget={budget}>
            <Button className={styles.cta} disabled={busy || !cart.can_checkout || !lines.length} onClick={() => { setChanged(false); setStage("pay"); }}>ไปชำระเงิน</Button>
          </Totals>
        </div>}

        {cart && stage === "pay" && <form className={styles.layout} onSubmit={pay}>
          <section className={styles.main}>
            <fieldset className={styles.card}>
              <legend>ที่อยู่จัดส่ง</legend>
              <div className={styles.fields}>
                <TextField label="ชื่อผู้รับ" required autoComplete="name" value={address.name} onChange={e => setAddress({ ...address, name: e.target.value })} />
                <TextField label="เบอร์โทร" required type="tel" autoComplete="tel" inputMode="tel" value={address.phone} onChange={e => setAddress({ ...address, phone: e.target.value })} />
                <TextField className={styles.wide} label="ที่อยู่" required autoComplete="street-address" value={address.line} onChange={e => setAddress({ ...address, line: e.target.value })} />
                <TextField label="รหัสไปรษณีย์" required autoComplete="postal-code" inputMode="numeric" pattern="[0-9]{5}" maxLength={5} value={address.postcode} onChange={e => setAddress({ ...address, postcode: e.target.value })} />
              </div>
            </fieldset>
            <fieldset className={styles.card} data-error={payError ? "" : undefined}>
              <legend>วิธีชำระเงิน</legend>
              {payError && <Alert tone="danger" title="ชำระเงินไม่ผ่าน">{payError}</Alert>}
              <div className={styles.methods}>
                {METHODS.map(m => <RadioCard key={m.value} name="method" value={m.value} title={m.title} subtitle={m.subtitle} checked={method === m.value} onChange={() => setMethod(m.value)} />)}
              </div>
              <p className={styles.note}>ในระบบสาธิตจะไม่ขอเลขบัตรหรือข้อมูลบัญชี</p>
            </fieldset>
          </section>
          <Totals count={count} total={total} budget={budget}>
            <label className={styles.agree}><input type="checkbox" required checked={agree} onChange={e => setAgree(e.target.checked)} />ยอมรับเงื่อนไขการสั่งซื้อและนโยบายคืนของ</label>
            <Button type="submit" className={styles.cta} disabled={busy}>{busy ? "กำลังชำระ…" : `${payError ? "ลองชำระอีกครั้ง" : "ชำระ"} ${baht(total)}`}</Button>
          </Totals>
        </form>}

        {stage === "done" && receipt && <section className={styles.done}>
          <span className={styles.doneIcon}><Icon name="checkCircle" size={32} /></span>
          <h1>สั่งซื้อแล้ว</h1>
          <p>เลขคำสั่งซื้อ {receipt.id.slice(0, 8).toUpperCase()}</p>
          <ul>{receipt.items.map(line => <li key={line.variant_id}><span>{line.name} {line.quantity} ชิ้น</span><b>{line.subtotal ? baht(amount(line.subtotal)) : ""}</b></li>)}</ul>
          <p className={styles.doneTotal}>รวม <b>{baht(amount(receipt.total))}</b></p>
          <Button className={styles.cta} onClick={backToRoom}>กลับไปที่ห้อง</Button>
          <Button variant="ghost" className={styles.cta} onClick={() => window.print()}><Icon name="download" size={16} />พิมพ์ใบเสร็จ</Button>
        </section>}
      </main>
    </div>
  );
}

function Totals({ count, total, budget, children }: { count: number; total: number; budget: number | null; children: React.ReactNode }) {
  const over = budget !== null && total > budget;
  return (
    <aside className={styles.summary} aria-label="สรุปยอด">
      <h2>สรุปยอด</h2>
      <dl>
        <div><dt>ราคาของ {count} ชิ้น</dt><dd>{baht(total)}</dd></div>
        <div><dt>ค่าส่ง</dt><dd>ร้านแจ้งภายหลัง</dd></div>
      </dl>
      <div className={styles.total}><span>จ่ายในห้องนี้</span><strong>{baht(total)}</strong></div>
      {budget !== null && <>
        <span className={styles.meter} data-over={over || undefined}><span style={{ width: `${Math.min(100, total / budget * 100)}%` }} /></span>
        <p className={over ? styles.over : styles.within}><Icon name={over ? "warning" : "checkCircle"} size={16} />
          {over ? `เกินงบ ${baht(budget)} ไป ${baht(total - budget)}` : `อยู่ในงบ ${baht(budget)} เหลืออีก ${baht(budget - total)}`}</p>
      </>}
      {children}
    </aside>
  );
}
