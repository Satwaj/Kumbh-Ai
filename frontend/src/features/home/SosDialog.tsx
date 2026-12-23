import { useMutation } from "@tanstack/react-query";
import { useEffect, useRef } from "react";
import { api } from "../../api/client";
import { Button, ErrorNote } from "../../components/ui/Form";
import { useText } from "../../i18n/useText";
import { findPosition } from "../../lib/geo";

async function callForHelp() {
  const position = await findPosition();
  await api("/sos", { body: position ? { place: { lat: position.lat, lng: position.lng } } : {} });
  return { withPlace: position !== null };
}

export function SosDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const t = useText();
  const ref = useRef<HTMLDialogElement>(null);
  const call = useMutation({ mutationFn: callForHelp });

  useEffect(() => {
    if (open) ref.current?.showModal();
    else ref.current?.close();
  }, [open]);

  const close = () => {
    call.reset();
    onClose();
  };

  const title = call.isSuccess ? t.sos.sent : call.isError ? t.sos.failed : call.isPending ? t.sos.sending : t.sos.title;
  return (
    <dialog
      ref={ref}
      onClose={close}
      aria-labelledby="sos-title"
      className="m-auto w-[min(92vw,34rem)] rounded-[var(--radius-block)] bg-card p-[clamp(1.75rem,4vw,3rem)] text-ink"
    >
      <h2 id="sos-title" className="display text-[clamp(2rem,4vw,3rem)] text-kumkum">
        {title}
      </h2>
      <div aria-live="assertive" className="mt-4 text-lead">
        {call.isSuccess && <p>{call.data.withPlace ? t.sos.sentWithPlace : t.sos.sentWithoutPlace}</p>}
        <ErrorNote error={call.error} />
        {call.isIdle && <p>{t.sos.explain}</p>}
      </div>
      <p className="mt-4 font-semibold text-deep">{t.sos.warning}</p>
      <div className="mt-7 flex flex-wrap gap-3">
        {!call.isSuccess && (
          <Button disabled={call.isPending} onClick={() => call.mutate()}>
            {call.isError ? t.common.retry : t.sos.confirm}
          </Button>
        )}
        <Button tone="quiet" onClick={close}>
          {call.isSuccess ? t.common.close : t.sos.cancel}
        </Button>
      </div>
    </dialog>
  );
}
