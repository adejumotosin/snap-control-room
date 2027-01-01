import type { Metadata } from "next";
import { AppShell } from "./components/app-shell";
import { dashboardData } from "./lib/dashboard";
import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "SNAP Control Room",
    template: "%s · SNAP Control Room",
  },
  description: "A governed synthetic population intelligence and scenario simulation workspace.",
  icons: {
    icon: "/favicon.svg",
    shortcut: "/favicon.svg",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en-GB" className="dark">
      <body>
        <AppShell version={dashboardData.version}>{children}</AppShell>
      </body>
    </html>
  );
}
