import type { Metadata } from "next";
import { BrandLogo } from "../_components/brand-logo";
import styles from "../hongchan.module.css";
import { buttonClass } from "../_components/ui";

export const metadata: Metadata = { title: "เข้าสู่ระบบ | Hongchan" };

export default async function SignIn({ searchParams }: {
  searchParams: Promise<{ error?: string | string[] }>;
}) {
  const { error } = await searchParams;

  return (
    <div className={styles.site}>
      <header className={styles.siteHeader}>
        <div className={styles.headerInner}>
          <BrandLogo />
        </div>
      </header>
      <main className={styles.signIn}>
        <section className={styles.signInCard} aria-labelledby="sign-in-title">
          <h1 id="sign-in-title">เข้าสู่ระบบ</h1>
          {error && <p role="alert">เข้าสู่ระบบไม่สำเร็จ กรุณาลองอีกครั้ง</p>}
          <p>เก็บห้องที่จัดไว้ แล้วกลับมาแก้ต่อได้</p>
          <a className={buttonClass("secondary")} href="/api/v1/auth/google/start/">เข้าด้วย Google</a>
        </section>
      </main>
    </div>
  );
}
