import type { ReactNode } from "react";
import type { Level, Urgency } from "../api/types";
import { LevelMark } from "../components/ui/LevelMark";
import { en } from "../i18n/en";

/** Staff screens are calm: small headings, plain panels, colour only where it means something. */
export function Card({ title, side, children, className = "" }: { title?: ReactNode; side?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={`rounded-3xl bg-card p-5 ${className}`}>
      {(title || side) && (
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          {title && <h2 className="text-xl font-semibold text-kumkum">{title}</h2>}
          {side}
        </div>
      )}
      {children}
    </section>
  );
}

export function PageTitle({ title, lead, children }: { title: string; lead?: string; children?: ReactNode }) {
  return (
    <div className="mb-5 flex flex-wrap items-end justify-between gap-4">
      <title>{`${title} | Control room`}</title>
      <div>
        <h1 className="display text-[clamp(1.9rem,2.6vw,2.6rem)] text-kumkum">{title}</h1>
        {lead && <p className="mt-1 max-w-[72ch] text-soft">{lead}</p>}
      </div>
      {children}
    </div>
  );
}

export const Badge = ({ children, dark }: { children: ReactNode; dark?: boolean }) => (
  <span className={`inline-block rounded-full px-3 py-0.5 text-sm font-semibold ${dark ? "bg-ink text-paper" : "bg-sand text-kumkum"}`}>{children}</span>
);
export const Simulated = () => <Badge dark>SIMULATED</Badge>;

const urgencyLevel: Record<Urgency, Level> = { low: "low", medium: "moderate", high: "high", critical: "critical" };
export const UrgencyMark = ({ urgency }: { urgency: Urgency }) => <LevelMark level={urgencyLevel[urgency]} label={en.urgencies[urgency]} />;

const small = "inline-flex min-h-11 items-center justify-center rounded-full px-4 font-semibold transition-colors disabled:opacity-50";
type SmallProps = { children: ReactNode; onClick?: () => void; disabled?: boolean; tone?: "main" | "quiet"; pressed?: boolean; title?: string };

export function Small({ children, tone = "quiet", pressed, ...button }: SmallProps) {
  const look = tone === "main" ? "bg-deep text-card hover:bg-kumkum" : "bg-sand text-kumkum hover:bg-line aria-pressed:bg-kumkum aria-pressed:text-paper";
  return (
    <button type="button" aria-pressed={pressed} className={`${small} ${look}`} {...button}>
      {children}
    </button>
  );
}
export const smallLink = `${small} bg-deep text-card hover:bg-kumkum`;

export const Empty = ({ children }: { children: ReactNode }) => <p className="py-6 text-soft">{children}</p>;

const whole = new Intl.NumberFormat("en-IN");
export const count = (value: number | null | undefined) => (value == null ? "No data" : whole.format(value));

export const STEP: Record<string, string> = {
  new: "Waiting for a team", assigned: "Team assigned", accepted: "On the way", reached: "Team has arrived", resolved: "Done",
  acknowledged: "Seen", open: "Open", matched: "Matched", closed: "Closed",
};
export const SCENARIO: Record<string, string> = {
  normal_day: "Normal day", amrit_snan: "Amrit Snan", ramkund_surge: "Ramkund surge", bridge_closed: "Bridge closed", medical_emergency: "Medical emergency",
};
