import "@fontsource/ibm-plex-sans-thai/400.css";
import "@fontsource/ibm-plex-sans-thai/500.css";
import "@fontsource/ibm-plex-sans-thai/600.css";
import "@fontsource/ibm-plex-sans-thai/700.css";
﻿import "@fontsource-variable/anuphan";
import "@fontsource-variable/playpen-sans-thai";
import "@fontsource/caprasimo";
import "@fontsource-variable/figtree";
import "@fontsource-variable/recursive";
import "./tokens.css";
import "./globals.css";
import type { Metadata } from "next";
export const metadata: Metadata = { title: "Hongchan | Room Planner", description: "วางแผนและจัดห้องในแบบของคุณ" };
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) { return <html lang="th"><body>{children}</body></html>; }
