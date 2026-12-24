import { useState } from "react";
import { Choice, ErrorNote } from "../../components/ui/Form";
import { en } from "../../i18n/en";
import type { Plan, PlanResult } from "../types";
import { Card, Empty, PageTitle, Simulated, Small } from "../ui";
import { useSend } from "../useStaffData";

type When = "end_percent" | "peak_percent";

/** Every zone, waiting beside this plan. */
function Compare({ nothing, plan }: { nothing: PlanResult; plan: PlanResult }) {
  const [when, setWhen] = useState<When>("end_percent");
  const [waiting, planned] = [nothing[when], plan[when]];
  const zones = Object.keys(waiting).sort((a, b) => waiting[b]! - waiting[a]!);
  const most = Math.max(100, ...Object.values(waiting), ...Object.values(planned)) * 1.05;
  const bar = (value: number, look: string) => (
    <span className="flex items-center gap-2">
      <span className={`h-2.5 rounded-r ${look}`} style={{ width: `${(86 * value) / most}%` }} />
      <span className="text-sm tabular-nums">{value}%</span>
    </span>
  );
  return (
    <div>
      <div className="mb-4">
        <Choice label="Show" value={when} onChange={setWhen} options={[["end_percent", "After one hour"], ["peak_percent", "At the fullest moment"]]} />
      </div>
      <p className="mb-3 flex flex-wrap gap-x-6">
        <span className="flex items-center gap-2">
          <span aria-hidden="true" className="h-2.5 w-6 rounded-r bg-line" /> If we wait
        </span>
        <span className="flex items-center gap-2">
          <span aria-hidden="true" className="h-2.5 w-6 rounded-r bg-deep" /> With this plan
        </span>
      </p>
      <dl className="space-y-2">
        {zones.map((zone) => (
          <div key={zone} className="grid grid-cols-[10.5rem_1fr] items-center gap-3">
            <dt>{en.zones[zone] ?? zone}</dt>
            <dd className="relative">
              {/* The safe limit, 100%. */}
              <span aria-hidden="true" className="absolute inset-y-[-4px] w-px bg-ink/50" style={{ left: `${(86 * 100) / most}%` }} />
              {bar(waiting[zone]!, "bg-line")}
              {bar(planned[zone]!, "bg-deep")}
            </dd>
          </div>
        ))}
      </dl>
      <p className="mt-3 text-soft">Share of the safe limit. The thin line is 100%.</p>
    </div>
  );
}

export function PlannerPage() {
  const run = useSend<Plan>();
  const decide = useSend<Plan>();
  const [shown, setShown] = useState(0);
  const plan = decide.data ? { ...run.data!, status: decide.data.status } : run.data;
  const option = plan?.options[shown];
  const find = () => {
    decide.reset();
    setShown(0);
    run.mutate({ path: "/planner/run" });
  };
  return (
    <>
      <PageTitle title="Plan Finder" lead="Tries many plans on a copy of the simulated crowd, one hour ahead, and shows the safest. It never changes anything by itself.">
        <Small tone="main" onClick={find} disabled={run.isPending}>
          {run.isPending ? "Testing plans" : plan ? "Find plans again" : "Find the safest plan"}
        </Small>
      </PageTitle>
      <ErrorNote error={run.error ?? decide.error} />
      {!plan && !run.isPending && (
        <Card>
          <Empty>Press the button to test closing a way, sending people elsewhere, and holding a gate for 10 minutes.</Empty>
        </Card>
      )}
      {plan && (
        <div aria-live="polite">
          <p className="mb-4 flex flex-wrap items-center gap-3 text-lg">
            <Simulated />
            <span>
              {plan.tested} plans tested for <strong>{en.zones[plan.zone_id] ?? plan.zone_id}</strong>, the fullest zone in the next hour.
            </span>
          </p>
          {plan.message && (
            <Card>
              <p className="text-xl font-semibold">{plan.message}</p>
            </Card>
          )}
          {option && (
            <div className="grid gap-4 xl:grid-cols-[1.1fr_1fr]">
              <ol className="space-y-4">
                {plan.options.map((item, i) => (
                  <li key={i}>
                    <button
                      type="button"
                      aria-pressed={i === shown}
                      onClick={() => setShown(i)}
                      className="w-full rounded-3xl border-2 border-transparent bg-card p-5 text-left hover:border-line aria-pressed:border-kumkum"
                    >
                      <span className="text-soft">{i === 0 ? "Safest plan" : `Choice ${i + 1}`}</span>
                      {item.steps.map((step) => (
                        <strong key={step} className="block text-xl leading-snug">
                          {step}
                        </strong>
                      ))}
                      <span className="mt-2 block">{item.reason}</span>
                    </button>
                  </li>
                ))}
              </ol>
              <Card title="Before and after">
                <Compare nothing={plan.do_nothing} plan={option} />
                <div className="mt-6 border-t border-line pt-5">
                  {plan.status === "waiting" ? (
                    <div className="flex flex-wrap items-center gap-2">
                      <Small tone="main" disabled={decide.isPending} onClick={() => decide.mutate({ path: `/planner/${plan.id}/accept`, body: { option: shown } })}>
                        Accept this plan
                      </Small>
                      <Small disabled={decide.isPending} onClick={() => decide.mutate({ path: `/planner/${plan.id}/reject` })}>
                        Reject all
                      </Small>
                      <span className="text-soft">The simulation waits while you decide.</span>
                    </div>
                  ) : (
                    <p className="text-lg font-semibold">
                      {plan.status === "accepted" ? "Accepted. The simulated crowd now follows this plan." : "Rejected. Nothing was changed."}
                    </p>
                  )}
                </div>
              </Card>
            </div>
          )}
        </div>
      )}
    </>
  );
}
