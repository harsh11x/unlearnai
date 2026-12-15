import type { Metadata, Viewport } from "next";
import { Inter, Space_Grotesk, JetBrains_Mono } from "next/font/google";
import "./globals.css";
import AppShell from "@/components/AppShell";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

const spaceGrotesk = Space_Grotesk({
  subsets: ["latin"],
  variable: "--font-space-grotesk",
  display: "swap",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-jetbrains-mono",
  display: "swap",
});

const SITE_URL = "https://www.remapstudios.com";
const DESCRIPTION =
  "Remap Studios is a desktop app that analyzes pretrained AI models and optimizes them through pruning and compression, then lets you run them locally. Early access.";

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: "Remap Studios — Make existing AI models smaller, faster, and more efficient",
  description: DESCRIPTION,
  openGraph: {
    title: "Remap Studios",
    description: DESCRIPTION,
    url: SITE_URL,
    siteName: "Remap Studios",
    type: "website",
    // [TODO: create 1200x630 OG image at /public/og.png]
    images: [{ url: "/og.png", width: 1200, height: 630, alt: "Remap Studios" }],
  },
  twitter: { card: "summary_large_image", title: "Remap Studios", description: DESCRIPTION },
  icons: {
    icon: "/favicon.svg",
    shortcut: "/logo.png",
    apple: "/logo.png",
  },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  maximumScale: 5,
  userScalable: true,
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html
      lang="en"
      className={`${inter.variable} ${spaceGrotesk.variable} ${jetbrainsMono.variable}`}
    >
      <body>
        <AppShell>{children}</AppShell>
      </body>
    </html>
  );
}
