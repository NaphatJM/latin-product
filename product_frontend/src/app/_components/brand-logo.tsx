import Image from "next/image";
import Link from "next/link";
import styles from "../hongchan.module.css";

export function BrandLogo() {
  return (
    <Link className={styles.wordmark} href="/" aria-label="hongchan หน้าแรก">
      <Image src="/hongchan-logo.png" alt="" width={769} height={664} sizes="56px" />
    </Link>
  );
}
