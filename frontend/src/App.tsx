import { lazy, Suspense } from "react";
import { BrowserRouter, Link, Route, Routes } from "react-router";
import { Layout } from "./components/layout/Layout";
import { Page } from "./components/layout/Page";
import { useText } from "./i18n/useText";
import { BandPage } from "./pages/BandPage";
import { FamilyPage } from "./pages/FamilyPage";
import { HomePage } from "./pages/HomePage";
import { JoinPage } from "./pages/JoinPage";
import { LostPage } from "./pages/LostPage";
import { ReportPage } from "./pages/ReportPage";

// The map library is large, so only people who open a map download it.
// The same goes for the staff area.
const RoutePage = lazy(() => import("./pages/RoutePage").then((page) => ({ default: page.RoutePage })));
const StaffApp = lazy(() => import("./staff/StaffApp").then((staff) => ({ default: staff.StaffApp })));

function NotFound() {
  const t = useText();
  return (
    <Page title={t.notFound.title} lead="" photo="ramkund-day">
      <Link to="/" className="pill bg-deep text-card">
        {t.notFound.home}
      </Link>
    </Page>
  );
}

export function App() {
  return (
    <BrowserRouter>
      <Suspense fallback={<div className="min-h-svh" />}>
        <Routes>
          <Route path="control/*" element={<StaffApp area="control" />} />
          <Route path="field" element={<StaffApp area="field" />} />
          <Route element={<Layout />}>
            <Route index element={<HomePage />} />
            <Route path="route" element={<RoutePage />} />
            <Route path="report" element={<ReportPage />} />
            <Route path="lost" element={<LostPage />} />
            <Route path="family" element={<FamilyPage />} />
            <Route path="band" element={<BandPage />} />
            <Route path="join" element={<JoinPage />} />
            <Route path="*" element={<NotFound />} />
          </Route>
        </Routes>
      </Suspense>
    </BrowserRouter>
  );
}
