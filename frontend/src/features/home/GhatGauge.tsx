const STEPS = 10;

/** Ten steps of a ghat. The fuller the place, the higher the crowd stands on the steps. */
export function GhatGauge({ percent }: { percent: number }) {
  return (
    <svg viewBox="0 0 400 128" className="w-full" aria-hidden="true">
      {Array.from({ length: STEPS }, (_, i) => {
        const taken = percent >= (i + 1) * 10 - 5;
        return (
          <rect
            key={i}
            x={i * 16}
            width={400 - i * 32}
            y={(STEPS - 1 - i) * 13}
            height="11"
            rx="2"
            className={`transition-[fill] duration-500 ${taken ? "fill-orange" : "fill-sand"}`}
          />
        );
      })}
    </svg>
  );
}
