import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "SNAP Control Room",
  description:
    "A governed synthetic population intelligence and scenario simulation workspace.",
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
    <html lang="en" className="dark">
      <body>{children}</body>
    </html>
  );
}
