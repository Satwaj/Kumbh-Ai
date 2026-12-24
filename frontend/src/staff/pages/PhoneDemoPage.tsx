import { useState } from "react";
import type { Level } from "../../api/types";
import { ErrorNote } from "../../components/ui/Form";
import { en } from "../../i18n/en";
import { findPosition } from "../../lib/geo";
import { Badge, Card, PageTitle, Small } from "../ui";
import { useLive, useSend } from "../useStaffData";

const fill: Record<Level, string> = { low: "bg-low", moderate: "bg-moderate", high: "bg-high", critical: "bg-critical", no_data: "bg-no-data" };
const RULE = { full: "Raised by safety rule: the zone is full", over_120_percent: "Raised by safety rule: over 120% of the limit" };

/** For the projector: scan, and watch the zone change colour. */
export function PhoneDemoPage() {
  const demo = useLive().data?.zones.find((zone) => zone.zone_id === "demo");
  const send = useSend();
  const [placed, setPlaced] = useState<"no" | "looking" | "yes" | "failed">("no");
  const putHere = async () => {
    setPlaced("looking");
    const position = await findPosition();
    if (!position) return setPlaced("failed");
    send.mutate({ path: "/zones/demo/place", method: "PUT", body: { lat: position.lat, lng: position.lng } }, { onSuccess: () => setPlaced("yes") });
  };
  if (!demo) return <p>Loading</p>;
  return (
    <>
      <PageTitle title="Phone demo" lead="Real phones, counted live. Nobody's name or number is stored.">
        <Badge>REAL</Badge>
      </PageTitle>
      <div className="grid gap-4 lg:grid-cols-2">
        <Card className="grid place-items-center text-center">
          <img src="/api/v1/zones/demo/qr" alt="QR code to join the Demo Zone" className="w-[min(100%,30rem)] rounded-2xl bg-white" />
          <p className="text-3xl font-semibold text-kumkum">Scan, then press Join</p>
        </Card>
        <div aria-live="polite" className={`flex min-h-[30rem] flex-col justify-between rounded-3xl p-[clamp(1.5rem,3vw,3rem)] text-white transition-colors duration-500 ${fill[demo.level]}`}>
          <p className="text-[clamp(2.5rem,5vw,5rem)] font-semibold leading-none">{en.levels[demo.level].name}</p>
          <div>
            <p className="text-[clamp(9rem,20vw,19rem)] font-semibold leading-[0.85] tabular-nums">{demo.people ?? 0}</p>
            <p className="mt-5 text-3xl">people here, room for {demo.safe_capacity}</p>
          </div>
          <p className="text-2xl">
            Risk score {Math.round(demo.score ?? 0)}
            {demo.safety_rule && <span className="block">{RULE[demo.safety_rule]}</span>}
            {demo.sources_disagree && <span className="block">Sources disagree, please check</span>}
          </p>
        </div>
      </div>
      <Card className="mt-4">
        <div className="flex flex-wrap items-center gap-4">
          <Small onClick={() => void putHere()} disabled={placed === "looking"}>
            Put the Demo Zone where I am
          </Small>
          <p>
            {placed === "yes"
              ? "Done. Phones within 60 metres can now join with GPS."
              : placed === "failed"
                ? "This device did not give its location."
                : "Only needed outdoors, for phones that join by GPS instead of the QR code."}
          </p>
        </div>
        <ErrorNote error={send.error} />
      </Card>
    </>
  );
}
