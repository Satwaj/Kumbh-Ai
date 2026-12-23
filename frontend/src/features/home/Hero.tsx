import type { CSSProperties } from "react";
import { useSos } from "../../components/layout/Layout";
import { Photo } from "../../components/ui/Photo";
import { useText } from "../../i18n/useText";

/** Five niches, tallest in the middle, so the photos stand like a temple skyline. */
const niches = [
  { photo: "boats", alt: "Pilgrims bathing beside painted boats", size: "h-[52%] w-[17%] max-md:hidden", delay: 0.35 },
  { photo: "kalaram", alt: "The dark stone domes of Kalaram Temple, Nashik", size: "h-[74%] w-[19%] max-md:h-[62%] max-md:w-[27%]", delay: 0.2 },
  { photo: "ramkund-dusk", alt: "Evening at Ramkund, with the lit ghat and temple tower in the water", size: "h-full w-[34%] max-md:w-[58%]", delay: 0.05 },
  { photo: "pilgrims", alt: "A long line of pilgrims in orange turbans", size: "h-[74%] w-[19%] max-md:h-[62%] max-md:w-[27%]", delay: 0.2 },
  { photo: "trimbakeshwar", alt: "The street to Trimbakeshwar Temple in the rain", size: "h-[52%] w-[17%] max-md:hidden", delay: 0.35 },
];

const petals = Array.from({ length: 14 }, (_, i) => ({
  left: `${(i * 37 + 5) % 100}%`,
  background: i % 3 ? "var(--color-marigold)" : "var(--color-orange)",
  "--size": `${10 + ((i * 7) % 9)}px`,
  "--drift": `${((i * 53) % 160) - 80}px`,
  "--turn": `${360 + i * 60}deg`,
  "--time": `${11 + ((i * 5) % 8)}s`,
  "--wait": `${-(i * 2.3)}s`,
}));

export function Hero() {
  const t = useText();
  const onHelp = useSos();
  return (
    <section className="relative overflow-hidden pt-26 md:pt-28">
      {/* First in the section, so the petals fall behind the words and the photos. */}
      <div aria-hidden="true" className="pointer-events-none absolute inset-0">
        {petals.map((petal, i) => (
          <span key={i} className="petal" style={petal as CSSProperties} />
        ))}
      </div>
      <div className="wrap relative z-10 text-center">
        <h1 className="display text-hero uppercase text-orange">
          {t.hero.first} <br />
          {t.hero.second}
        </h1>
        <p className="mx-auto mt-4 max-w-[54ch] text-lead text-kumkum">{t.hero.lead}</p>
        <div className="mt-5 flex flex-wrap justify-center gap-3">
          <a href="#crowd" className="pill bg-kumkum text-paper hover:bg-ink">
            {t.hero.action}
          </a>
          <button type="button" onClick={onHelp} className="pill border-2 border-kumkum text-kumkum hover:bg-kumkum hover:text-paper">
            {t.sos.call}
          </button>
        </div>
      </div>

      <div className="relative mt-6 h-[clamp(340px,66svh,740px)]">
        <div className="sun absolute left-1/2 top-[6%] aspect-square w-[max(74vw,520px)] rounded-full bg-orange" />
        <div className="wrap relative flex h-full items-end justify-center gap-[clamp(8px,1.4vw,24px)]">
          {niches.map(({ photo, alt, size, delay }) => (
            <div key={photo} className={`arch rise shrink-0 ${size}`} style={{ "--delay": `${delay}s` } as CSSProperties}>
              <Photo name={photo} alt={alt} priority />
            </div>
          ))}
        </div>
      </div>

    </section>
  );
}
