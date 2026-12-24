import { useQueryClient } from "@tanstack/react-query";
import { createContext, use, type ReactNode } from "react";
import { Link, NavLink, Navigate, Route, Routes } from "react-router";
import { api, ApiError } from "../api/client";
import type { Account } from "../api/types";
import { Button, ErrorNote } from "../components/ui/Form";
import { AccountForm } from "../features/account/AccountForm";
import { useAccount } from "../hooks/usePublicData";
import { EnglishOnly } from "../i18n/useText";
import { time } from "../lib/geo";
import { AiPage } from "./pages/AiPage";
import { AnnouncePage } from "./pages/AnnouncePage";
import { CameraPage } from "./pages/CameraPage";
import { CommandPage } from "./pages/CommandPage";
import { FieldPage } from "./pages/FieldPage";
import { IncidentsPage } from "./pages/IncidentsPage";
import { LostCasesPage } from "./pages/LostCasesPage";
import { PhoneDemoPage } from "./pages/PhoneDemoPage";
import { PlannerPage } from "./pages/PlannerPage";
import { ReplayPage } from "./pages/ReplayPage";
import { ResourcesPage } from "./pages/ResourcesPage";
import { RoutesPage } from "./pages/RoutesPage";
import { SafetyPage } from "./pages/SafetyPage";
import { ShiftReportPage } from "./pages/ShiftReportPage";
import type { AlertRow, Page } from "./types";
import { Card } from "./ui";
import { useSocket, type Connection } from "./useSocket";
import { useStaff } from "./useStaffData";

const pages = [
  ["", "Command centre", CommandPage],
  ["incidents", "Incidents and teams", IncidentsPage],
  ["planner", "Plan Finder", PlannerPage],
  ["routes", "Safer routes", RoutesPage],
  ["announce", "Announcements", AnnouncePage],
  ["lost", "Lost and found", LostCasesPage],
  ["resources", "Resources", ResourcesPage],
  ["safety", "Safety tools", SafetyPage],
  ["phones", "Phone demo", PhoneDemoPage],
  ["camera", "Camera", CameraPage],
  ["replay", "Replay", ReplayPage],
  ["report", "Shift report", ShiftReportPage],
  ["ai", "AI results", AiPage],
] as const;

const ConnectionContext = createContext<Connection>({ connected: false, lastAt: null });
export const useConnection = () => use(ConnectionContext);

export function Paused() {
  const { connected, lastAt } = useConnection();
  if (connected) return null;
  return (
    <p role="alert" className="mb-4 rounded-2xl bg-marigold px-5 py-3 font-semibold text-ink print:hidden">
      Live updates paused. {lastAt ? `Last update at ${time(lastAt)}.` : "Connecting."} Trying again.
    </p>
  );
}

/** On every control-room page, so a forgotten alert is seen wherever the officer is working. */
function Unanswered() {
  const alerts = useStaff<Page<AlertRow>>(["alerts"], "/alerts").data?.items;
  const waiting = alerts?.filter((alert) => alert.status === "new" && alert.escalated_at) ?? [];
  if (!waiting.length) return null;
  return (
    <p role="alert" className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-kumkum px-5 py-3 text-lg font-semibold text-paper print:hidden">
      {waiting.length === 1 ? `Nobody has answered: ${waiting[0]!.title}` : `${waiting.length} alerts are still waiting for an answer`}
      <Link to="/control" className="inline-flex min-h-11 items-center underline underline-offset-4 focus-visible:outline-marigold">
        Go to the alerts
      </Link>
    </p>
  );
}

function useSignOut() {
  const client = useQueryClient();
  return async () => {
    await api("/auth/logout", { method: "POST" }).catch(() => {});
    client.removeQueries({ queryKey: ["staff"] });
    await client.resetQueries({ queryKey: ["account"] });
  };
}

function Live({ children }: { children: ReactNode }) {
  return <ConnectionContext value={useSocket()}>{children}</ConnectionContext>;
}

function ControlRoom({ account }: { account: Account }) {
  const signOut = useSignOut();
  return (
    <div className="min-h-svh xl:grid xl:grid-cols-[15rem_1fr] print:block">
      <header className="bg-kumkum p-4 text-paper xl:sticky xl:top-0 xl:flex xl:h-svh xl:flex-col xl:overflow-y-auto print:hidden">
        <p className="px-3 font-display text-2xl tracking-tight xl:mb-6 xl:mt-2">Kumbh Suraksha</p>
        <nav aria-label="Control room" className="flex flex-wrap gap-1 max-xl:mt-3 xl:flex-col xl:flex-nowrap">
          {pages.map(([path, name]) => (
            <NavLink
              key={path}
              to={path ? `/control/${path}` : "/control"}
              end
              className={({ isActive }) =>
                `flex min-h-11 items-center whitespace-nowrap rounded-full px-4 font-medium focus-visible:outline-marigold ${isActive ? "bg-paper text-kumkum" : "hover:bg-paper/10"}`
              }
            >
              {name}
            </NavLink>
          ))}
        </nav>
        <div className="mt-auto px-3 max-xl:mt-3 max-xl:flex max-xl:items-center max-xl:gap-5">
          <p className="font-semibold">{account.name}</p>
          <button type="button" onClick={() => void signOut()} className="min-h-11 underline underline-offset-4 focus-visible:outline-marigold">
            Sign out
          </button>
        </div>
      </header>
      <main className="min-w-0 p-[clamp(1rem,2vw,1.75rem)]">
        <Paused />
        <Unanswered />
        <Routes>
          {pages.map(([path, , Screen]) => (
            <Route key={path} path={path} element={<Screen />} />
          ))}
          <Route path="*" element={<Navigate to="/control" replace />} />
        </Routes>
      </main>
    </div>
  );
}

function SignIn({ message }: { message?: string }) {
  const signOut = useSignOut();
  return (
    <main className="grid min-h-svh place-items-center p-5">
      <div className="w-full max-w-md">
        <title>Staff sign-in</title>
        <h1 className="display mb-6 text-5xl text-orange">Control room and field teams</h1>
        <Card>
          {message ? (
            <div className="space-y-4">
              <p className="text-lead">{message}</p>
              <button type="button" onClick={() => void signOut()} className="pill bg-deep text-card">
                Use another account
              </button>
            </div>
          ) : (
            <AccountForm canSignUp={false} />
          )}
        </Card>
      </div>
    </main>
  );
}

export function StaffApp({ area }: { area: "control" | "field" }) {
  const account = useAccount();
  const signOut = useSignOut();
  let screen: ReactNode;
  if (account.isPending) screen = <main className="p-10 text-lead">Loading</main>;
  else if (!account.data && !(account.error instanceof ApiError && account.error.status === 401)) {
    // The server is down. That is not the same as being signed out.
    screen = (
      <main className="mx-auto max-w-xl space-y-4 p-10">
        <ErrorNote error={account.error} />
        <Button onClick={() => void account.refetch()}>Try again</Button>
      </main>
    );
  } else if (!account.data) screen = <SignIn />;
  else if (account.data.role === "citizen") screen = <SignIn message="This account cannot open the staff area." />;
  else if (account.data.role === "field")
    screen = area === "field" ? <Live><FieldPage account={account.data} onSignOut={() => void signOut()} /></Live> : <Navigate to="/field" replace />;
  else screen = area === "control" ? <Live><ControlRoom account={account.data} /></Live> : <Navigate to="/control" replace />;
  return <EnglishOnly>{screen}</EnglishOnly>;
}
