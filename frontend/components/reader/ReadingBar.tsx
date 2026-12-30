"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";
import Icon from "./Icon";

const levels = ["Small", "Standard", "Large", "Extra large"];
const key = "smartnews.text-size.v1";

export default function ReadingBar({ children }: { children: ReactNode }) {
  const bar = useRef<HTMLDivElement>(null);
  const timeout = useRef<number | undefined>(undefined);
  const [size, setSize] = useState(1);
  const [copied, setCopied] = useState(false);
  const [manualLink, setManualLink] = useState("");

  useEffect(() => {
    const node = bar.current!;
    const links = Array.from(node.querySelectorAll<HTMLAnchorElement>("nav a"));
    const sections = links.map(link => document.getElementById(link.hash.slice(1)));
    let frame = 0;
    let active = -1;
    function update() {
      frame = 0;
      const threshold = node.offsetHeight + 42;
      let next = 0;
      for (let i = 1; i < sections.length; i++) {
        const top = sections[i]?.getBoundingClientRect().top;
        if (top !== undefined && top <= threshold) next = i;
      }
      const last = sections.at(-1);
      if (last && last.getBoundingClientRect().top < window.innerHeight * .65 &&
          window.scrollY + window.innerHeight >= document.documentElement.scrollHeight - 2) {
        next = sections.length - 1;
      }
      if (active !== next) {
        links[active]?.removeAttribute("aria-current");
        links[next].setAttribute("aria-current", "location");
        active = next;
      }
    }
    function schedule() {
      if (!frame) frame = requestAnimationFrame(update);
    }
    update();
    window.addEventListener("scroll", schedule, { passive: true });
    window.addEventListener("resize", schedule);
    const observer = new ResizeObserver(schedule);
    observer.observe(node.closest("article")!);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("scroll", schedule);
      window.removeEventListener("resize", schedule);
      observer.disconnect();
      window.clearTimeout(timeout.current);
    };
  }, []);

  useEffect(() => {
    // Defer reading device preferences until after hydration.
    const frame = requestAnimationFrame(() => {
      try {
        const saved = Number(localStorage.getItem(key) ?? 1);
        if (levels[saved]) setSize(saved);
      } catch { /* Reading also works when storage is disabled. */ }
    });
    return () => cancelAnimationFrame(frame);
  }, []);

  function resize(value: number) {
    setSize(value);
    try { localStorage.setItem(key, String(value)); } catch { /* Keep this page's size. */ }
  }

  async function copy() {
    try {
      await navigator.clipboard.writeText(location.href);
      window.clearTimeout(timeout.current);
      setCopied(true);
      timeout.current = window.setTimeout(() => setCopied(false), 2200);
    } catch {
      setManualLink(location.href);
      document.getElementById("rd-copy")?.showPopover();
    }
  }

  return (
    <div className="rd-bar" data-size={size} ref={bar}>
      <nav aria-label="In this article">{children}</nav>
      <div className="rd-controls">
        <button popoverTarget="rd-type" aria-label="Text size" title="Text size" className="rd-aa">Aa</button>
        <div popover="auto" id="rd-type" className="rd-pop">
          <div className="rd-pop-header">Text size
            <button aria-label="Close text size" popoverTarget="rd-type" popoverTargetAction="hide"><Icon name="close" size={16}/></button>
          </div>
          <div className="rd-sizes" role="group" aria-label="Article text size">
            {levels.map((label, i) => <button key={label} aria-label={label} title={label}
              style={{ fontSize: 16 + 3*i }} aria-pressed={i === size} onClick={() => resize(i)}>A</button>)}
          </div>
          <p aria-live="polite">{levels[size]}</p>
        </div>
        <button className="rd-print" onClick={() => window.print()} aria-label="Print article" title="Print article">
          <Icon name="print" size={18} />
        </button>
        <button className="rd-copy" aria-label="Copy link" title="Copy link" onClick={copy}>
          <Icon name={copied ? "check" : "copy"} size={19} /><span>{copied ? "Copied" : "Copy link"}</span>
        </button>
        <span className="sr-only" role="status">{copied && "Link copied"}</span>
        <div className="rd-pop" id="rd-copy" popover="auto">
          <label htmlFor="rd-url">Copy this link</label>
          <input id="rd-url" value={manualLink} readOnly onFocus={e => e.target.select()} />
        </div>
      </div>
    </div>
  );
}
