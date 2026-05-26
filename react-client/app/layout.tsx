import type { Metadata, Viewport } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Snake (Nokia 3310)",
  description: "Classic Nokia 3310 Snake — Next.js client driven by the Python core.",
};

export const viewport: Viewport = {
  themeColor: "#9bbc0f",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
