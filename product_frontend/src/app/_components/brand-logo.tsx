import Image from "next/image";
import Link from "next/link";
import styles from "../hongchan.module.css";

export function BrandLogo() {
  return (
    <Link className={styles.wordmark} href="/" aria-label="hongchan หน้าแรก">
      <Image src="/hongchan-header.png" alt="" width={1742} height={748} sizes="84px" />
    </Link>
  );
}
