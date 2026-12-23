import type { UseQueryResult } from "@tanstack/react-query";
import type { Zone } from "../../api/public";
import { LevelMark } from "../../components/ui/LevelMark";
import { en as t } from "../../i18n/en";
import { GhatGauge } from "./GhatGauge";

const share = (zone: Zone) => Math.round((100 * (zone.people ?? 0)) / zone.safe_capacity);
const number = new Intl.NumberFormat("en-IN");

type Props = { zones: UseQueryResult<Zone[]>; chosen: Zone | undefined; onChoose: (id: string) => void };

export function CrowdNow({ zones, chosen, onChoose }: Props) {
  return (
    <section id="crowd" className="relative z-10 -mt-[var(--radius-block)] rounded-t-[var(--radius-block)] bg-orange">
      <div className="wrap py-[clamp(4rem,8vw,8rem)]">
        <div className="flex flex-wrap items-end justify-between gap-6">
          <h2 className="display max-w-[12ch] text-title text-paper">{t.crowd.title}</h2>
          <p className="max-w-[40ch] font-medium text-ink">
            <span className="mr-2 inline-block rounded-full bg-ink px-3 py-0.5 text-sm font-semibold text-paper">{t.crowd.simulated}</span>
            {t.crowd.simulatedHelp}
          </p>
        </div>

        {chosen ? (
          <div className="mt-10 grid gap-4 lg:grid-cols-2">
            <div className="flex flex-col justify-between gap-8 rounded-[var(--radius-block)] bg-card p-[clamp(1.5rem,3vw,3rem)]" aria-live="polite">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <h3 className="display text-[clamp(1.9rem,3.2vw,3.2rem)] text-kumkum">{chosen.name}</h3>
                <LevelMark level={chosen.level} />
              </div>
              <GhatGauge percent={share(chosen)} />
              <div className="flex flex-wrap items-end justify-between gap-x-8 gap-y-3">
                <p>
                  <span className="display text-[clamp(3.5rem,7vw,7rem)] text-orange">{share(chosen)}%</span>
                  <span className="block text-soft">
                    {t.crowd.full}, {number.format(chosen.people ?? 0)} {t.crowd.people}
                  </span>
                </p>
                <p className="max-w-[24ch] text-lead font-semibold text-kumkum">{t.levels[chosen.level].advice}</p>
              </div>
            </div>

            <ul aria-label={t.crowd.choose} className="overflow-hidden rounded-[var(--radius-block)] bg-kumkum p-[clamp(0.5rem,1vw,1rem)]">
              {zones.data?.map((zone) => {
                const active = zone.zone_id === chosen.zone_id;
                return (
                  <li key={zone.zone_id}>
                    <button
                      type="button"
                      aria-pressed={active}
                      onClick={() => onChoose(zone.zone_id)}
                      className="flex min-h-14 w-full items-center justify-between gap-4 rounded-full px-[clamp(1rem,2vw,2rem)] py-2 text-left text-paper transition-colors hover:bg-paper/10 focus-visible:outline-marigold aria-pressed:bg-paper aria-pressed:text-kumkum"
                    >
                      <span className="font-display text-[clamp(1.15rem,1.8vw,1.7rem)] tracking-tight">{zone.name}</span>
                      <span className="flex shrink-0 items-center gap-4">
                        <span className="tabular-nums">{share(zone)}%</span>
                        <span className="w-[7.2rem] rounded-full bg-paper px-3 py-1 text-sm">
                          <LevelMark level={zone.level} />
                        </span>
                      </span>
                    </button>
                  </li>
                );
              })}
            </ul>
          </div>
        ) : (
          <div className="mt-10 rounded-[var(--radius-block)] bg-card p-10 text-lead" role="status">
            {zones.isError ? (
              <>
                <p className="font-semibold">{t.crowd.failed}</p>
                <p className="mt-1 text-soft">{zones.error.message}</p>
                <button type="button" onClick={() => void zones.refetch()} className="pill mt-5 bg-kumkum text-paper hover:bg-ink">
                  {t.crowd.retry}
                </button>
              </>
            ) : (
              t.crowd.loading
            )}
          </div>
        )}
      </div>
    </section>
  );
}
