import { RouteFinder } from "../../features/route/RouteFinder";
import { PageTitle, Simulated } from "../ui";

/** The same answer that a pilgrim gets, so the control room can guide people by phone or loudspeaker. */
export function RoutesPage() {
  return (
    <>
      <PageTitle title="Safer routes" lead="What the public app tells people right now. It uses the live risk of every zone and avoids critical ones when it can.">
        <Simulated />
      </PageTitle>
      <RouteFinder />
    </>
  );
}
