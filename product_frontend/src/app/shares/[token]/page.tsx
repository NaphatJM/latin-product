import type { Metadata } from "next";
import { SharedDesign } from "./shared-design";

export const metadata: Metadata = {
  title: "ห้องที่แชร์ | hongchan",
  robots: { index: false, follow: false },
  referrer: "no-referrer",
};

export default async function SharePage({ params }: { params: Promise<{ token: string }> }) {
  const { token } = await params;
  return <SharedDesign token={token} />;
}
