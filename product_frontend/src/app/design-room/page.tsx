import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import HabitatEditor from "./habitat-editor";
import styles from "./workspace.module.css";

export const metadata: Metadata = { title: "ทดลองจัดห้อง 3 มิติ | Hongchan" };

export default function DesignRoomPage() {
  if (process.env.NEXT_PUBLIC_FURNITURE_DEMO !== "true") {
    notFound();
  }

  return (
    <main className={styles.workspace}>
      <header className={styles.header}>
        <Link href="/">กลับหน้าหลัก</Link>
        <h1>ทดลองจัดห้อง 3 มิติ</h1>
        <p>บันทึกแบบจัดห้องในเบราว์เซอร์นี้</p>
      </header>
      <HabitatEditor />
    </main>
  );
}
