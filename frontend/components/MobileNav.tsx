"use client";
import { useRef } from "react";
import Link from "next/link";

interface Props {
  categories: { slug: string; label: string }[];
}

const NAV_LINKS = [
  { href: "/", label: "Home" },
  { href: "/briefing", label: "Daily Briefing" },
  { href: "/stories", label: "Stories" },
  { href: "/reviews", label: "Claim reviews" },
  { href: "/coverage", label: "Sources & framing" },
  { href: "/narratives", label: "Narratives" },
  { href: "/sources", label: "Sources" },
  { href: "/search", label: "Search" },
];

export default function MobileNav({ categories }: Props) {
  const drawer = useRef<HTMLDialogElement>(null);
  const close = () => drawer.current?.close();

  return (
    <>
      {/* The article header also uses this for the category list. */}
      <button
        className="site-menu md:hidden flex items-center justify-center w-9 h-9 rounded-xl text-gray-500 hover:bg-gray-100 transition-colors shrink-0"
        onClick={() => drawer.current?.showModal()}
        aria-haspopup="dialog"
        aria-label="Open menu"
      >
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round">
          <line x1="3" y1="6" x2="21" y2="6" />
          <line x1="3" y1="12" x2="21" y2="12" />
          <line x1="3" y1="18" x2="21" y2="18" />
        </svg>
      </button>

      <dialog ref={drawer} aria-label="Site menu" className="site-drawer"
        onClick={event => { if (event.target === event.currentTarget) close(); }}>
        <div>
          {/* Header */}
          <div style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            padding: "18px 20px",
            borderBottom: "1px solid #f3f4f6",
            flexShrink: 0,
          }}>
            <span style={{ fontWeight: 900, fontSize: "17px", letterSpacing: "-0.02em" }}>
              <span style={{ color: "#2563eb" }}>Smart</span>
              <span style={{ color: "#111827" }}>News</span>
            </span>
            <button
              onClick={close}
              aria-label="Close menu"
              style={{
                width: 44, height: 44,
                display: "flex", alignItems: "center", justifyContent: "center",
                borderRadius: 10, color: "#6b7280",
                border: "none", background: "#f9fafb", cursor: "pointer",
              }}
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round">
                <line x1="18" y1="6" x2="6" y2="18" />
                <line x1="6" y1="6" x2="18" y2="18" />
              </svg>
            </button>
          </div>

          {/* Nav links */}
          <div style={{ display: "flex", flexDirection: "column", padding: "6px 0" }}>
            {NAV_LINKS.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                onClick={close}
                style={{
                  padding: "14px 20px",
                  fontSize: "15px",
                  fontWeight: 500,
                  color: "#1f2937",
                  textDecoration: "none",
                  display: "block",
                  borderBottom: "1px solid #f9fafb",
                }}
              >
                {item.label}
              </Link>
            ))}
          </div>

          {/* Categories */}
          {categories.length > 0 && (
            <div style={{ padding: "20px", borderTop: "1px solid #f3f4f6", marginTop: 4 }}>
              <p style={{
                fontSize: "10px", fontWeight: 700, color: "#475569",
                textTransform: "uppercase", letterSpacing: "0.1em", marginBottom: "12px",
              }}>
                Categories
              </p>
              <div style={{ display: "flex", flexWrap: "wrap", gap: "8px" }}>
                {categories.map((c) => (
                  <Link
                    key={c.slug}
                    href={`/category/${c.slug}`}
                    onClick={close}
                    style={{
                      borderRadius: "9999px",
                      backgroundColor: "#f3f4f6",
                      padding: "6px 13px",
                      fontSize: "12px",
                      fontWeight: 500,
                      color: "#374151",
                      textDecoration: "none",
                    }}
                  >
                    {c.label}
                  </Link>
                ))}
              </div>
            </div>
          )}
        </div>
      </dialog>
    </>
  );
}
