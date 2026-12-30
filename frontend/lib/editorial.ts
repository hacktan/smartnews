import { Newsreader } from "next/font/google";
import { photos } from "./photos";

export const font = Newsreader({ subsets: ["latin"], variable: "--reader-type", fallback: ["Georgia", "serif"] });

export const covers: Record<string, [string, string]> = {
  ...Object.fromEntries(Object.entries(photos).map(([id, photo]) => [id, [photo.file, photo.alt] as [string, string]])),
  "house-ai-hearing-20261229": ["hearing", "A hearing microphone, the US Capitol dome and printed circuits."],
  "claude-desktop-test-20261229": ["desktop", "A fingerprint dissolves into pixels above a laptop keyboard."],
  "singapore-megaspeed-20261228": ["servers", "A crane lifting a computer chip above a container terminal."],
  "569f1b849ec55df364e45a62d8c88c30": ["launch", "A rocket lifts off above a stock exchange."],
  "3bc28cb2116e9a29dd2bd8f00e105ca6": ["caffeine", "A fruit fly and an espresso cup under a crescent moon."],
  "e4d4dc46cb8253e96f7ae6c9d94802d4": ["admissions", "A graduation cap over a campus and a pile of documents."],
};

export function coverPath(id: string) {
  return photos[id] ? `/photos/${photos[id].file}` : `/illustrations/${covers[id]?.[0] ?? "press"}`;
}

export function photoMetadata(id: string, title: string, description: string) {
  const photo = photos[id];
  if (!photo) return {};
  const site = process.env.NEXT_PUBLIC_SITE_URL ?? "https://frontend-chi-brown-98.vercel.app";
  const url = new URL(`${coverPath(id)}.webp`, site).href;
  return {
    openGraph: {
      type: "article" as const, siteName: "SmartNews", title, description,
      images: [{ url, alt: `${photo.caption} ${photo.credit}` }],
    },
    twitter: { card: "summary_large_image" as const, title, description, images: [url] },
  };
}
