import Link from "next/link";
import { BrandLogo } from "./_components/brand-logo";
import styles from "./hongchan.module.css";
import { buttonClass } from "./_components/ui";

export default function NotFound() {
  return (
    <div className={styles.site}>
      <header className={styles.siteHeader}><div className={styles.headerInner}><BrandLogo /></div></header>
      <main className={styles.signIn}>
        <section className={styles.signInCard}>
          <p>404</p>
          <h1>ไม่พบหน้านี้</h1>
          <p>ลิงก์อาจถูกย้ายหรือพิมพ์ไม่ครบ</p>
          <Link className={buttonClass()} href="/">กลับหน้าแรก</Link>
        </section>
      </main>
    </div>
  );
}
