import type { Place } from "../../api/types";
import { time } from "../../lib/geo";
import { Card, Empty, PageTitle } from "../ui";
import { useStaff } from "../useStaffData";

type Scan = { id: string; first_name: string; contact: string; last_scan: { at: string; location: Place } };

export function SafetyPage() {
  const scans = useStaff<{ items: Scan[] }>(["scans"], "/bands/scans", { every: 15_000 }).data?.items;
  const family = useStaff<{ groups: number; groups_with_alert: number }>(["family"], "/groups/overview", { every: 10_000 }).data;
  return (
    <>
      <PageTitle title="Safety tools" lead="People found by their QR band, and how many family groups need attention." />
      <div className="grid gap-4 xl:grid-cols-[1.6fr_1fr]">
        <Card title="Scanned bands">
          {scans?.length === 0 && <Empty>No finder has shared a place yet.</Empty>}
          <ul>
            {scans?.map((scan) => (
              <li key={scan.id} className="flex flex-wrap items-center justify-between gap-4 border-b border-line py-3 last:border-0">
                <span>
                  <strong className="block text-xl">{scan.first_name}</strong>
                  Found at {time(scan.last_scan.at)}.{" "}
                  <a
                    href={`https://www.openstreetmap.org/?mlat=${scan.last_scan.location.lat}&mlon=${scan.last_scan.location.lng}#map=18/${scan.last_scan.location.lat}/${scan.last_scan.location.lng}`}
                    target="_blank"
                    rel="noreferrer"
                    className="underline underline-offset-4"
                  >
                    See the place
                  </a>
                </span>
                <a href={`tel:${scan.contact.replace(/[ -]/g, "")}`} className="inline-flex min-h-11 items-center rounded-full bg-deep px-5 font-semibold text-card hover:bg-kumkum">
                  Call the family, {scan.contact}
                </a>
              </li>
            ))}
          </ul>
        </Card>
        <Card title="Family Guard">
          <p className="text-5xl font-semibold text-kumkum">{family?.groups_with_alert ?? 0}</p>
          <p>groups with someone too far away</p>
          <p className="mt-4 text-soft">{family?.groups ?? 0} groups in total. We show numbers only: where families are stays private.</p>
        </Card>
      </div>
    </>
  );
}
