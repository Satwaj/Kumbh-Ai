import { useMutation } from "@tanstack/react-query";
import { useEffect, useRef } from "react";
import { type Place, sendSos } from "../../api/public";
import { en as t } from "../../i18n/en";

/** The phone's place, or null when it is refused or slow. Help must never wait for GPS. */
function findPlace(): Promise<Place | null> {
  return new Promise((done) => {
    if (!navigator.geolocation) return done(null);
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => done({ lat: coords.latitude, lng: coords.longitude }),
      () => done(null),
      { enableHighAccuracy: true, timeout: 6000, maximumAge: 30_000 },
    );
  });
}

export function SosDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const ref = useRef<HTMLDialogElement>(null);
  const call = useMutation({
    mutationFn: async () => {
      const place = await findPlace();
      await sendSos(place);
      return { withPlace: place !== null };
    },
  });
  const { reset } = call;

  useEffect(() => {
    if (open) ref.current?.showModal();
    else ref.current?.close();
  }, [open]);

  const close = () => {
    reset();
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
        {call.isError && <p>{call.error.message}</p>}
        {call.isIdle && <p>{t.sos.explain}</p>}
      </div>
      <p className="mt-4 font-semibold text-deep">{t.sos.warning}</p>
      <div className="mt-7 flex flex-wrap gap-3">
        {!call.isSuccess && (
          <button type="button" disabled={call.isPending} onClick={() => call.mutate()} className="pill bg-deep text-card hover:bg-kumkum disabled:opacity-60">
            {call.isError ? t.sos.retry : t.sos.confirm}
          </button>
        )}
        <button type="button" onClick={close} className="pill border-2 border-kumkum text-kumkum hover:bg-sand">
          {call.isSuccess ? t.sos.close : t.sos.cancel}
        </button>
      </div>
    </dialog>
  );
}
