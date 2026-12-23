import type { ShownState } from "../../hooks/useHealth";
import { useLanguage } from "../../i18n/useLanguage";

type Props = { name: string; state: ShownState; help: string };

/** One service and its state. No green or red here: those colours are kept for crowd risk. */
export function StatusLine({ name, state, help }: Props) {
  const { t } = useLanguage();
  return (
    <div className="border-t border-line py-4">
      <div className="flex justify-between gap-6 text-lg">
        <dt>{name}</dt>
        <dd className="font-semibold">{t[state]}</dd>
      </div>
      {(state === "unavailable" || state === "unknown") && <p className="mt-1 text-soft">{help}</p>}
    </div>
  );
}
