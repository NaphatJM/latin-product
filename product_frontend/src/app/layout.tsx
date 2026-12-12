import "@fontsource-variable/anuphan";
import "@fontsource-variable/playpen-sans-thai";
import "@fontsource/caprasimo";
import "@fontsource-variable/figtree";
import "@fontsource-variable/recursive";
import "./tokens.css";
import "./globals.css";
import type { Metadata } from "next";
export const metadata: Metadata = { title: "Roomspace | Room Planner", description: "วางแผนและจัดห้องในแบบของคุณ" };
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) { return <html lang="th"><body>{children}</body></html>; }
