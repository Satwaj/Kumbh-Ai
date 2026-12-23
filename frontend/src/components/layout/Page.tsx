import type { ReactNode } from "react";
import { Photo } from "../ui/Photo";

type Props = { title: string; lead: string; photo: string; children: ReactNode };

/** An inner page: a clear headline, one sentence, then the thing itself. */
export function Page({ title, lead, photo, children }: Props) {
  return (
    <div className="wrap pb-[clamp(4rem,8vw,8rem)] pt-28 md:pt-32 print:p-0">
      <title>{title}</title>
      <div className="flex items-end justify-between gap-10 print:hidden">
        <div>
          <h1 className="display max-w-[14ch] text-title text-orange">{title}</h1>
          <p className="mt-5 max-w-[56ch] text-lead text-kumkum">{lead}</p>
        </div>
        <div className="arch hidden h-[clamp(200px,20vw,320px)] w-[clamp(160px,16vw,260px)] shrink-0 md:block">
          <Photo name={photo} alt="" priority />
        </div>
      </div>
      <div className="mt-[clamp(2rem,4vw,3.5rem)] print:m-0">{children}</div>
    </div>
  );
}
