import Link from "next/link";
import { BrandLogo } from "./_components/brand-logo";
import styles from "./hongchan.module.css";
import { buttonClass } from "./_components/ui";

// Figma N16
export default function NotFound() {
  return (
    <div className={styles.site}>
      <header className={styles.siteHeader}><div className={styles.headerInner}><BrandLogo /></div></header>
      <main className={styles.notFound}>
        <img src="/hongchan-room.png" alt="" width={240} height={150} />
        <h1>หาห้องนี้ไม่เจอ</h1>
        <p>ลิงก์อาจพิมพ์ผิด หรือหน้านี้ย้ายไปแล้ว</p>
        <div>
          <Link className={buttonClass()} href="/">กลับหน้าแรก</Link>
          <Link className={buttonClass("secondary")} href="/">โปรเจกต์ของฉัน</Link>
        </div>
      </main>
    </div>
  );
}
