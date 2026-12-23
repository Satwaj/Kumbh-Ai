import { useMutation } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { api } from "../api/client";
import { Page } from "../components/layout/Page";
import { Button, Choice, CodeCard, ErrorNote, Input, Panel } from "../components/ui/Form";
import { Tracker } from "../components/ui/Tracker";
import { useText } from "../i18n/useText";

type Side = "missing" | "found";

function PhotoField() {
  const t = useText();
  const [url, setUrl] = useState<string | null>(null);
  useEffect(() => () => void (url && URL.revokeObjectURL(url)), [url]);
  return (
    <label className="flex cursor-pointer items-center gap-5 rounded-3xl border-2 border-dashed border-line p-4 font-semibold hover:border-deep focus-within:border-deep">
      <span className="arch block h-32 w-24 shrink-0 bg-sand">{url && <img src={url} alt="" className="size-full object-cover" />}</span>
      <span>
        {url ? t.lost.change : t.lost.photo}
        <span className="block font-normal text-soft">{t.lost.photoHelp}</span>
      </span>
      <input
        type="file"
        name="photo"
        accept="image/jpeg,image/png,image/webp"
        required
        className="sr-only"
        onChange={(event) => {
          const file = event.target.files?.[0];
          setUrl(file ? URL.createObjectURL(file) : null);
        }}
      />
    </label>
  );
}

function LostForm({ side }: { side: Side }) {
  const t = useText();
  const send = useMutation({
    mutationFn: (form: FormData) => {
      // An empty optional field means "not given", which the server expects to be absent.
      for (const [name, value] of [...form.entries()]) if (value === "") form.delete(name);
      form.set("consent", "true");
      return api<{ code: string }>(side === "missing" ? "/lost" : "/found", { body: form });
    },
  });
  if (send.data) {
    return (
      <div role="status" className="space-y-6">
        <h2 className="display text-[clamp(1.9rem,3vw,3rem)] text-kumkum">{t.lost.done}</h2>
        <CodeCard label={t.common.code} code={send.data.code} help={t.common.keepCode} />
      </div>
    );
  }
  return (
    <form
      className="space-y-5"
      onSubmit={(event) => {
        event.preventDefault();
        send.mutate(new FormData(event.currentTarget));
      }}
    >
      <PhotoField />
      {side === "missing" ? (
        <>
          <div className="grid gap-5 sm:grid-cols-[1fr_7rem]">
            <Input label={t.lost.personName} name="name" required maxLength={80} />
            <Input label={t.lost.age} name="age" type="number" inputMode="numeric" min={0} max={120} required />
          </div>
          <Input label={t.lost.clothes} name="clothes" required maxLength={200} />
          <Input label={t.lost.lastSeen} name="last_seen" required maxLength={200} />
          <Input label={t.lost.contact} name="contact" type="tel" required pattern="\+?[0-9][0-9 \-]{6,17}" autoComplete="tel" />
          <Input label={t.lost.email} name="email" type="email" autoComplete="email" maxLength={200} />
        </>
      ) : (
        <>
          <Input label={t.lost.foundAt} name="place" required maxLength={200} />
          <Input label={t.lost.clothes} name="clothes" maxLength={200} />
          <Input label={t.lost.contactOptional} name="contact" type="tel" pattern="\+?[0-9][0-9 \-]{6,17}" autoComplete="tel" />
        </>
      )}
      <label className="flex cursor-pointer gap-3">
        <input type="checkbox" required className="mt-1 size-6 shrink-0 accent-deep" />
        {t.lost.consent}
      </label>
      <ErrorNote error={send.error} />
      <Button type="submit" disabled={send.isPending}>
        {send.isPending ? t.common.sending : t.common.send}
      </Button>
      <p className="text-soft">{t.lost.private}</p>
    </form>
  );
}

export function LostPage() {
  const t = useText();
  const [side, setSide] = useState<Side>("missing");
  return (
    <Page title={t.lost.title} lead={t.lost.lead} photo="devotees">
      <div className="grid items-start gap-4 lg:grid-cols-[1.5fr_1fr]">
        <Panel>
          <div className="mb-7">
            <Choice label={t.lost.title} value={side} onChange={setSide} options={[["missing", t.lost.missing], ["found", t.lost.found]]} />
          </div>
          <LostForm key={side} side={side} />
        </Panel>
        <Panel className="!bg-sand">
          <Tracker title={t.lost.checkTitle} path={(code) => `/lost/${code}/status`} />
        </Panel>
      </div>
    </Page>
  );
}
