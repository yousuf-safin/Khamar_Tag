import type { Metadata, Viewport } from "next";
import { Familjen_Grotesk, Hind_Siliguri } from "next/font/google";
import "./globals.css";

import { Providers } from "@/lib/queries/provider";
import { ToastHost } from "@/components/ui/Toast";

const grotesk = Familjen_Grotesk({
  subsets: ["latin"],
  variable: "--font-grotesk",
  display: "swap",
});

const siliguri = Hind_Siliguri({
  subsets: ["bengali", "latin"],
  weight: ["400", "600", "700"],
  variable: "--font-siliguri",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Khamar Tag — খামার হিসাব",
  description: "One record per animal: feed, weight, milk and eggs, health, cost and profit.",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#EDF1EA",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="bn">
      <body className={`${grotesk.variable} ${siliguri.variable} font-sans`}>
        <Providers>
          <ToastHost>{children}</ToastHost>
        </Providers>
      </body>
    </html>
  );
}
