"use client";

import Link from "next/link";

export default function PageError() {
  return (
    <section className="mx-auto max-w-xl py-28 text-center text-slate-900">
      <h1 className="text-2xl font-bold">This page is temporarily unavailable</h1>
      <p className="mt-3 text-slate-600">The news service may still be starting up. Try again in a moment.</p>
      <div className="mt-6 flex justify-center gap-6">
        <button className="cursor-pointer font-semibold text-blue-700 underline" onClick={() => window.location.reload()}>Retry</button>
        <Link className="text-blue-700 underline" href="/">Top stories</Link>
      </div>
    </section>
  );
}
