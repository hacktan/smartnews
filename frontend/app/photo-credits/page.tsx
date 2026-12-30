import Link from "next/link";
import Image from "next/image";
import { photos } from "@/lib/photos";

export const metadata = { title: "Photo credits" };

export default function PhotoCredits() {
  return (
    <section className="mx-auto max-w-3xl text-slate-950">
      <h1 className="mb-3 text-3xl font-bold tracking-tight">Photo credits</h1>
      <p className="mb-6 leading-relaxed text-slate-600">
        We link each photograph to the original and its terms. Archive images provide context.
        SmartNews resizes images, converts them to WebP or AVIF and crops previews to fit the page.
        Creative Commons images retain the license shown below.
      </p>
      <ul className="divide-y divide-slate-200">
        {Object.entries(photos).map(([id, photo]) => (
          <li key={id} id={photo.file} className="flex items-start gap-5 py-5">
            <Image unoptimized src={`/photos/${photo.file}-thumb.webp`} width={120} height={90}
              className="aspect-4/3 w-1/4 max-w-32 rounded-md object-cover" alt={photo.alt} />
            <div className="text-sm leading-6">
              <Link className="font-semibold hover:underline" href={`/article/${id}`}>{photo.caption}</Link>
              <p>{photo.credit}</p>
              <p className="text-blue-700 underline underline-offset-2">
                <a href={photo.original}>Original image</a>{" · "}<a href={photo.terms}>{photo.license}</a>
              </p>
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
