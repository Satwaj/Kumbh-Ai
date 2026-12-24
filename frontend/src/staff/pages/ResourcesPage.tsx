import type { FacilityType } from "../../api/types";
import { LevelMark } from "../../components/ui/LevelMark";
import { en } from "../../i18n/en";
import type { Staffing, Team } from "../types";
import { Card, count, PageTitle, Simulated } from "../ui";
import { useStaff } from "../useStaffData";

const cell = "border-b border-line py-2.5 pr-4 text-left";

export function ResourcesPage() {
  const staffing = useStaff<{ items: Staffing[] }>(["staffing"], "/staffing", { every: 5000 }).data?.items;
  const teams = useStaff<{ items: Team[] }>(["teams"], "/teams").data?.items;
  const facilities = useStaff<Record<FacilityType, number>>(["facilities"], "/facilities/counts").data;
  return (
    <>
      <PageTitle title="Resources" lead="Where teams will be needed in 30 minutes, and what is available now." />
      <Card title="Teams needed in 30 minutes" side={<Simulated />} className="mb-4 overflow-x-auto">
        <table className="w-full min-w-[42rem]">
          <thead className="text-soft">
            <tr>
              {["Zone", "Level", "People in 30 min", "Needed", "There now", "Missing"].map((name) => (
                <th key={name} scope="col" className={`${cell} font-medium`}>
                  {name}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="tabular-nums">
            {staffing?.map((row) => (
              <tr key={row.zone_id}>
                <th scope="row" className={`${cell} font-semibold`}>
                  {row.name}
                </th>
                <td className={cell}>
                  <LevelMark level={row.level} />
                </td>
                <td className={cell}>{count(row.people_in_30_minutes)}</td>
                <td className={cell}>{row.teams_needed}</td>
                <td className={cell}>{row.teams_here}</td>
                <td className={`${cell} text-lg font-semibold`}>{row.teams_missing || "None"}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="mt-3 text-soft">Our assumption: one team for every 1,500 people. This is not an official rule.</p>
      </Card>
      <div className="grid gap-4 lg:grid-cols-2">
        <Card title="Teams">
          <ul>
            {teams?.map((team) => (
              <li key={team.id} className="flex justify-between gap-4 border-b border-line py-2.5 last:border-0">
                <strong>{team.name}</strong>
                <span className={team.status === "busy" ? "font-semibold text-deep" : "text-soft"}>{team.status === "busy" ? "On a task" : "Free"}</span>
              </li>
            ))}
          </ul>
          <p className="mt-3 text-soft">Sample teams for the demo.</p>
        </Card>
        <Card title="Places on the map">
          <ul>
            {facilities &&
              (Object.entries(facilities) as [FacilityType, number][]).map(([kind, total]) => (
                <li key={kind} className="flex justify-between gap-4 border-b border-line py-2.5 last:border-0">
                  <strong>{en.facilities[kind]}</strong>
                  <span className="tabular-nums">{total}</span>
                </li>
              ))}
          </ul>
          <p className="mt-3 text-soft">From OpenStreetMap, so places that nobody has mapped are missing.</p>
        </Card>
      </div>
    </>
  );
}
