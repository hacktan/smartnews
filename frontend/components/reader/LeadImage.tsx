"use client";

import { useRef, useState } from "react";
import Icon from "./Icon";

interface Props {
  src: string;
  alt: string;
  credit: string;
  illustration: boolean;
}

export default function LeadImage({ src, alt, credit, illustration }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [expanded, setExpanded] = useState(false);
  const [failed, setFailed] = useState(false);
  const small = src.replace(".webp", "-small.webp");

  if (failed) {
    if (illustration) return null;
    return <LeadImage src="/illustrations/press.webp" illustration
      alt="A magnifying glass over printed newspapers." credit="AI illustration by SmartNews" />;
  }

  return (
    <figure className="rd-image">
      <button aria-label="Enlarge image" aria-haspopup="dialog" type="button" onClick={() => {
        setExpanded(true);
        dialog.current?.showModal();
      }}>
        {/* Publisher photos stay on their original hosts. Detect failures before hydration too. */}
        <picture>
          {illustration && <source media="(max-width: 520px)" srcSet={small} />}
          <img src={src} width="1152" height="768" alt={alt} fetchPriority="high" referrerPolicy="no-referrer"
            srcSet={illustration ? `${small} 672w, ${src} 1152w` : undefined}
            sizes={illustration ? "(max-width: 860px) 91vw, (max-width: 1280px) 44vw, 546px" : undefined}
            ref={image => { if (image?.complete && !image.naturalWidth) setFailed(true); }}
            onError={() => setFailed(true)} />
        </picture>
        <span><Icon name="expand" size={17} /></span>
      </button>
      <figcaption>{credit}</figcaption>
      <dialog ref={dialog} aria-label="Enlarged image" onClick={e => {
        if (e.target === e.currentTarget) dialog.current?.close();
      }}>
        <button aria-label="Close image" onClick={() => dialog.current?.close()}><Icon name="close"/></button>
        {/* eslint-disable-next-line @next/next/no-img-element */}
        {expanded && <img src={src} width="1152" height="768" alt={alt} referrerPolicy="no-referrer" />}
        <p>{credit}</p>
      </dialog>
    </figure>
  );
}
