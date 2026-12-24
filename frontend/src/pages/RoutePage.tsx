import { Page } from "../components/layout/Page";
import { RouteFinder } from "../features/route/RouteFinder";
import { useText } from "../i18n/useText";

export function RoutePage() {
  const t = useText();
  return (
    <Page title={t.route.title} lead={t.route.lead} photo="procession">
      <RouteFinder />
    </Page>
  );
}
