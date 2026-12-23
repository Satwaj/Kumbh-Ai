import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useLocation } from "react-router";
import { api } from "../api/client";
import type { Band, NewBand } from "../api/types";
import { Page } from "../components/layout/Page";
import { Button, ErrorNote, Input, Panel } from "../components/ui/Form";
import { AccountForm } from "../features/account/AccountForm";
import { useAccount } from "../hooks/usePublicData";
import { fill, useText } from "../i18n/useText";
import { findPosition, time } from "../lib/geo";

/** What a finder sees after scanning a band. */
function FinderView({ token }: { token: string }) {
  const t = useText();
  const band = useQuery({
    queryKey: ["band", token],
    queryFn: () => api<{ first_name: string }>("/bands/scan", { body: { token } }),
    retry: false,
    staleTime: Infinity,
  });
  const share = useMutation({
    mutationFn: async () => {
      const position = await findPosition();
      if (!position) return false;
      await api("/bands/scan", { body: { token, place: { lat: position.lat, lng: position.lng } } });
      return true;
    },
  });
  const title = band.data ? fill(t.band.foundTitle, { name: band.data.first_name }) : band.error ? t.band.inactive : t.common.loading;
  return (
    <Page title={title} lead={t.band.foundLead} photo="devotees">
      <Panel className="max-w-3xl space-y-5">
        <ErrorNote error={band.error ?? share.error} />
        {band.data && (
          <div aria-live="polite" className="space-y-5">
            {share.data ? (
              <p className="text-lead font-semibold">{t.band.shared}</p>
            ) : (
              <Button onClick={() => share.mutate()} disabled={share.isPending}>
                {share.isPending ? t.common.locating : t.band.share}
              </Button>
            )}
            {share.data === false && <p>{t.sos.sentWithoutPlace}</p>}
          </div>
        )}
        <p className="font-semibold text-deep">{t.sos.warning}</p>
      </Panel>
    </Page>
  );
}

function OwnerView() {
  const t = useText();
  const client = useQueryClient();
  const account = useAccount();
  const bands = useQuery({
    queryKey: ["bands", account.data?.id],
    queryFn: ({ signal }) => api<{ items: Band[] }>("/bands", { signal }).then(({ items }) => items),
    enabled: Boolean(account.data),
  });
  const refresh = () => client.invalidateQueries({ queryKey: ["bands"] });
  const create = useMutation({
    mutationFn: (form: FormData) => api<NewBand>("/bands", { body: Object.fromEntries(form) }),
    onSuccess: refresh,
  });
  const switchOff = useMutation({ mutationFn: (id: string) => api(`/bands/${id}`, { method: "DELETE" }), onSuccess: refresh });
  const signOut = useMutation({
    mutationFn: () => api("/auth/logout", { method: "POST" }),
    onSuccess: () => client.resetQueries({ queryKey: ["account"] }),
  });

  if (account.isPending) return <Panel>{t.common.loading}</Panel>;
  if (!account.data) {
    return (
      <Panel className="max-w-2xl space-y-6">
        <p className="text-lead font-semibold">{t.band.signIn}</p>
        <AccountForm />
      </Panel>
    );
  }
  return (
    <div className="grid items-start gap-4 lg:grid-cols-2 print:block">
      <Panel className="print:p-0">
        {create.data ? (
          <div role="status" className="space-y-5">
            <p className="text-lead font-semibold print:hidden">{t.band.ready}</p>
            {/* Always black on white, so that every phone can read it. */}
            <figure className="w-fit rounded-3xl bg-white p-4 text-center">
              <img src={create.data.qr} alt={`QR, ${create.data.first_name}`} className="w-60" />
              <figcaption className="font-semibold">{t.name}</figcaption>
            </figure>
            <div className="flex flex-wrap gap-3 print:hidden">
              <Button onClick={() => window.print()}>{t.band.print}</Button>
              <Button tone="quiet" onClick={() => create.reset()}>
                {t.band.create}
              </Button>
            </div>
          </div>
        ) : (
          <form
            className="space-y-5"
            onSubmit={(event) => {
              event.preventDefault();
              create.mutate(new FormData(event.currentTarget));
            }}
          >
            <Input label={t.band.firstName} name="first_name" required maxLength={40} />
            <Input label={t.band.contact} name="contact" type="tel" required pattern="\+?[0-9][0-9 \-]{6,17}" autoComplete="tel" />
            <ErrorNote error={create.error} />
            <Button type="submit" disabled={create.isPending}>
              {t.band.create}
            </Button>
          </form>
        )}
      </Panel>
      <Panel className="!bg-sand print:hidden">
        <h2 className="display text-[clamp(1.7rem,2.6vw,2.5rem)] text-kumkum">{t.band.yours}</h2>
        <ErrorNote error={bands.error ?? switchOff.error} />
        {bands.data?.length === 0 && <p className="mt-3">{t.band.none}</p>}
        <ul className="mt-3">
          {bands.data?.map((band) => (
            <li key={band.id} className="flex items-center justify-between gap-4 border-b border-line py-3">
              <span>
                <strong className="block text-lead">{band.first_name}</strong>
                {band.last_scan && `${t.band.scanned} ${time(band.last_scan.at)}`}
              </span>
              <Button tone="quiet" disabled={switchOff.isPending} onClick={() => switchOff.mutate(band.id)}>
                {t.band.off}
              </Button>
            </li>
          ))}
        </ul>
        <p className="mt-6 text-soft">{account.data.email}</p>
        <button type="button" onClick={() => signOut.mutate()} className="min-h-11 font-semibold underline underline-offset-4">
          {t.account.signOut}
        </button>
      </Panel>
    </div>
  );
}

export function BandPage() {
  const t = useText();
  // After "#", so the band's token never reaches a server log.
  const token = useLocation().hash.slice(1);
  if (token) return <FinderView token={token} />;
  return (
    <Page title={t.band.title} lead={t.band.lead} photo="kalaram">
      <OwnerView />
    </Page>
  );
}
