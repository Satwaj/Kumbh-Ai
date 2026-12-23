import type { ShownState } from "../../hooks/useHealth";
import { useLanguage } from "../../i18n/useLanguage";

type Props = { name: string; state: ShownState; help: string };

/** One service and its state. No green or red here: those colours are kept for crowd risk. */
export function StatusLine({ name, state, help }: Props) {
  const { t } = useLanguage();
  return (
    <div className="border-t border-ink-line py-6">
      <dt className="display float-left text-title">{name}</dt>
      <dd className="display text-right text-title">{t[state]}</dd>
      {(state === "unavailable" || state === "unknown") && (
        <dd className="clear-both max-w-[60ch] pt-3 text-on-ink-soft">{help}</dd>
      )}
    </div>
  );
}
