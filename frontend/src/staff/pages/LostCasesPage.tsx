import { useState } from "react";
import { ErrorNote } from "../../components/ui/Form";
import { time } from "../../lib/geo";
import type { LostCase, Page } from "../types";
import { Badge, Card, Empty, PageTitle, Small, STEP } from "../ui";
import { useSend, useStaff } from "../useStaffData";

type Matches = { available: boolean; items: LostCase[]; note?: string };

const who = (item: LostCase) => (item.kind === "missing" ? (item.details.name ?? "Missing person") : "Found person");

function Face({ item, size }: { item: LostCase; size: string }) {
  return (
    <span className={`arch block shrink-0 bg-sand ${size}`}>
      {item.photo_id && <img src={`/api/v1/lost/${item.id}/photo`} alt={who(item)} loading="lazy" className="size-full object-cover" />}
    </span>
  );
}

function Details({ item }: { item: LostCase }) {
  const { age, clothes, place, contact, email } = item.details;
  const rows = [
    ["Age", age],
    ["Clothes", clothes],
    [item.kind === "missing" ? "Last seen" : "Is now at", place],
    ["Phone", contact],
    ["Email", email],
  ].filter(([, value]) => value !== undefined && value !== null && value !== "");
  return (
    <dl>
      {rows.map(([name, value]) => (
        <div key={name} className="flex gap-3">
          <dt className="w-24 shrink-0 text-soft">{name}</dt>
          <dd className="font-medium">{value}</dd>
        </div>
      ))}
    </dl>
  );
}

function Check({ item }: { item: LostCase }) {
  const send = useSend();
  const open = item.status === "open";
  const matches = useStaff<Matches>(["lost", item.id, "matches"], `/lost/${item.id}/matches`, { enabled: open }).data;
  const close = () => {
    if (window.confirm("Close this case? The photos and contact details are deleted at once and cannot be brought back.")) send.mutate({ path: `/lost/${item.id}/close` });
  };
  return (
    <Card title={who(item)} side={<Badge>{STEP[item.status]}</Badge>}>
      <div className="flex flex-wrap gap-6">
        <Face item={item} size="h-56 w-44" />
        <Details item={item} />
      </div>
      <ErrorNote error={send.error} />
      {open && (
        <div className="mt-6 border-t border-line pt-5">
          <h3 className="text-lg font-semibold">Possible matches</h3>
          {matches && !matches.available && <Empty>Face comparison is not available for this case.</Empty>}
          {matches?.available && matches.items.length === 0 && <Empty>Nobody similar so far. This list fills up when new photos arrive.</Empty>}
          {matches && matches.items.length > 0 && <p className="mb-3">{matches.note}</p>}
          <ul className="space-y-3">
            {matches?.items.map((match) => (
              <li key={match.id} className="flex flex-wrap items-center gap-5 rounded-2xl bg-paper p-3">
                <Face item={match} size="h-32 w-24" />
                <div className="grow">
                  <Details item={match} />
                  <p className="text-soft">Face similarity {match.similarity} (0.36 or more is shown)</p>
                </div>
                <Small
                  tone="main"
                  disabled={send.isPending}
                  onClick={() => {
                    if (window.confirm("Is this the same person? You have compared face, clothes, age and place.")) send.mutate({ path: `/lost/${item.id}/confirm`, body: { match_id: match.id } });
                  }}
                >
                  Same person
                </Small>
              </li>
            ))}
          </ul>
        </div>
      )}
      {item.status === "matched" && <p className="mt-5 text-lg font-semibold">Matched. The family sees "contact the help desk" under their code.</p>}
      {item.status !== "closed" && (
        <div className="mt-5">
          <Small disabled={send.isPending} onClick={close}>
            Close case and delete photos
          </Small>
        </div>
      )}
    </Card>
  );
}

export function LostCasesPage() {
  const cases = useStaff<Page<LostCase>>(["lost", "list"], "/lost").data?.items;
  const [id, setId] = useState<string | null>(null);
  const chosen = cases?.find((item) => item.id === id) ?? cases?.[0];
  return (
    <>
      <PageTitle title="Lost and found" lead="The computer only suggests. It is weaker for children and old photos, so always compare clothes, age and place. Every photo you open is written to the audit log." />
      <div className="grid gap-4 xl:grid-cols-[1fr_1.6fr]">
        <Card title="Cases" className="self-start">
          {cases?.length === 0 && <Empty>No cases yet. They arrive from the public lost-and-found page.</Empty>}
          <ul className="space-y-1">
            {cases?.map((item) => (
              <li key={item.id}>
                <button type="button" aria-pressed={item.id === chosen?.id} onClick={() => setId(item.id)} className="flex w-full items-center gap-4 rounded-2xl p-2.5 text-left hover:bg-paper aria-pressed:bg-sand">
                  <Face item={item} size="h-20 w-16" />
                  <span>
                    <strong className="block text-lg">{who(item)}</strong>
                    {item.details.place && <span className="block">{item.details.place}</span>}
                    <span className="text-soft">
                      {item.kind === "missing" ? "Missing" : "Found"}, {STEP[item.status]?.toLowerCase()}, {time(item.created_at)}
                    </span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </Card>
        {chosen && <Check key={chosen.id} item={chosen} />}
      </div>
    </>
  );
}
