import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Device models",
  description: "Interactive 3D models of the Advantech MIC-770 and Teltonika RUT956.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
