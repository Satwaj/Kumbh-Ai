import { en } from "../i18n/en";
import { SCENARIO } from "./ui";

export type Event = { id: string; type: string; zone_id: string | null; data: Record<string, unknown>; at: string };

/** One line of the diary in plain words, for the replay and the shift report. */
export function describe({ type, zone_id, data }: Event): string {
  const zone = zone_id ? (en.zones[zone_id] ?? zone_id) : "";
  const text: Record<string, string> = {
    level_changed: `${zone} went from ${data.from} to ${data.to}`,
    alert_created: `Alert: ${data.title}`,
    alert_escalated: `Nobody had answered: ${data.title}`,
    alert_acknowledged: `Alert seen${zone && `, ${zone}`}`,
    alert_assigned: `Alert has a team${zone && `, ${zone}`}`,
    alert_resolved: `Alert closed${zone && `, ${zone}`}`,
    incident_created: `New incident: ${data.type}${zone && `, ${zone}`}`,
    team_assigned: `${data.team} sent${zone && ` to ${zone}`}`,
    incident_accepted: "The team is on its way",
    incident_reached: "The team has arrived",
    incident_resolved: "Incident done",
    plan_accepted: `Plan accepted: ${(data.steps as string[] | undefined)?.join(", ")}`,
    scenario_started: `Scenario: ${SCENARIO[String(data.scenario)] ?? data.scenario}`,
    missing_person_reported: "A missing person was reported",
    found_person_reported: "A found person was reported",
    person_found: "An officer confirmed a match",
  };
  return text[type] ?? type.replaceAll("_", " ");
}
