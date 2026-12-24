import type { Level } from "../../api/types";
import { useText } from "../../i18n/useText";

const look: Record<Level, { colour: string; bars: number }> = {
  low: { colour: "text-low", bars: 1 },
  moderate: { colour: "text-moderate", bars: 2 },
  high: { colour: "text-high", bars: 3 },
  critical: { colour: "text-critical", bars: 4 },
  no_data: { colour: "text-no-data", bars: 0 },
};

/** The risk level as bars, colour and a word, so it never depends on colour alone. */
export function LevelMark({ level, label }: { level: Level; label?: string }) {
  const t = useText();
  const { colour, bars } = look[level];
  return (
    <span className={`inline-flex items-center gap-2 font-semibold ${colour}`}>
      <svg viewBox="0 0 22 16" className="h-4 w-[22px]" aria-hidden="true">
        {[0, 1, 2, 3].map((i) => (
          <rect key={i} x={i * 6} y={12 - i * 4} width="4" height={4 + i * 4} fill="currentColor" opacity={i < bars ? 1 : 0.22} />
        ))}
      </svg>
      {label ?? t.levels[level].name}
    </span>
  );
}
