import Image from "next/image";
import Link from "next/link";
import styles from "../hongchan.module.css";
import { buttonClass } from "./ui";

const steps = [
  ["เลือกวิธีสร้างห้อง", "ระบุขนาดห้อง หรือใช้รูปตัวอย่างเพื่อทดลองสร้างห้อง 3D"],
  ["ลองจัดของจริง", "เลือกเฟอร์นิเจอร์จากแค็ตตาล็อก แล้วลองวางให้พอดีกับพื้นที่"],
  ["ดูรายการของ", "บันทึกแบบห้องหรือทดลองชำระเงินจำลอง"],
];

const questions = [
  ["ต้องลงโปรแกรมไหม?", "เปิดใช้ได้ในเบราว์เซอร์บนคอมพิวเตอร์"],
  ["เริ่มโดยไม่มีรูปห้องได้ไหม?", "ได้ เลือกสร้างห้องจากขนาด แล้วระบุความกว้าง ความยาว และความสูง"],
  ["ลองสร้างห้องจากรูปได้ไหม?", "รุ่นสาธิตใช้รูปห้องตัวอย่างเพื่อสร้างห้อง 3D จำลอง"],
  ["จะถูกเรียกเก็บเงินไหม?", "ขั้นตอนชำระเงินเป็นการจำลอง ไม่มีการเรียกเก็บเงินหรือส่งคำสั่งซื้อให้ร้านค้า"],
];

export function Landing() {
  return (
    <>
      <section className={styles.landingHero} aria-labelledby="hero-title">
        <h1 id="hero-title"><span>ชั้น</span><strong>หาห้อง</strong></h1>
        <Link href="/signin/" className={styles.keyLink} aria-label="เริ่มจัดห้อง">
          <span className={styles.key} aria-hidden="true" />
        </Link>
      </section>
      <section className={styles.landingIntro}>
        <p>ลองจัดเฟอร์นิเจอร์จากร้านค้าลงในห้อง 3D ดูว่าวางได้ไหมก่อนตัดสินใจซื้อ</p>
        <div>
          <Link href="/signin/" className={buttonClass()}>เริ่มจัด hong เลยฟรี</Link>
          <a href="#rooms" className={buttonClass("secondary")}>ดูห้องตัวอย่าง</a>
        </div>
      </section>
      <section className={styles.landingHow} id="how-it-works">
        <h2>จัดห้องของคุณใน 3 ขั้น</h2>
        <ol>
          {steps.map(([title, detail], index) => (
            <li key={title}>
              <span className={styles.stepNumber} aria-hidden="true">{index + 1}</span>
              <h3>{title}</h3>
              <p>{detail}</p>
            </li>
          ))}
        </ol>
      </section>
      <section className={styles.landingRooms} id="rooms">
        <h2>ลองดู <em>ห้องตัวอย่าง</em></h2>
        <Link className={styles.roomPreview} href="/signin/" aria-label="เข้าสู่ระบบเพื่อเริ่มจัดห้อง">
          <Image src="/hongchan-room.png" alt="ตัวอย่างการจัดเฟอร์นิเจอร์ในห้อง 3D" width={960} height={720} sizes="(max-width: 480px) 240px, 299px" />
          <span aria-hidden="true">↗</span>
        </Link>
      </section>
      <section className={styles.landingFaq} id="faq">
        <h2>คำถามที่พบบ่อย</h2>
        <div>
          {questions.map(([question, answer]) => (
            <details key={question}><summary>{question}</summary><p>{answer}</p></details>
          ))}
        </div>
      </section>
      <footer className={styles.landingFooter}>
        <h2>ชั้นอยากเปลี่ยนมู้ดห้องแล้วยัง?</h2>
        <Link href="/signin/"><span className={styles.key} aria-hidden="true" />เอาดิ!</Link>
        <small>© 2026 Hongchan, Co</small>
      </footer>
    </>
  );
}
