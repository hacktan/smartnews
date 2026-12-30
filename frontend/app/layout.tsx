import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import Navbar from "@/components/Navbar";
import Footer from "@/components/Footer";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });

export const metadata: Metadata = {
  title: { default: "SmartNews", template: "%s | SmartNews" },
  description: "Compare how publishers cover the same story and explore the evidence behind their claims.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={inter.variable}>
      <body className="min-h-screen bg-[#f8f9fb] antialiased">
        <a href="#main-content" className="sr-only focus:not-sr-only focus:fixed focus:top-1 focus:left-2 focus:z-50 focus:rounded-lg focus:bg-white focus:p-3 focus:text-blue-800">
          Skip to content
        </a>
        <Navbar />
        <main id="main-content" className="mx-auto max-w-7xl px-4 py-8 sm:py-12">{children}</main>
        <Footer />
      </body>
    </html>
  );
}
