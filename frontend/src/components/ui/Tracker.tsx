import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "../../api/client";
import type { Tracked } from "../../api/types";
import { useText } from "../../i18n/useText";
import { time } from "../../lib/geo";
import { Button, ErrorNote, Input } from "./Form";

/** Look up a report or a lost-person case by the code its sender wrote down. */
export function Tracker({ title, path }: { title: string; path: (code: string) => string }) {
  const t = useText();
  const [code, setCode] = useState("");
  const look = useMutation({ mutationFn: (value: string) => api<Tracked>(path(encodeURIComponent(value))) });
  return (
    <div>
      <h2 className="display text-[clamp(1.7rem,2.6vw,2.5rem)] text-kumkum">{title}</h2>
      <form
        className="mt-4 flex flex-wrap items-end gap-3"
        onSubmit={(event) => {
          event.preventDefault();
          look.mutate(code.trim().toUpperCase());
        }}
      >
        <div className="min-w-48 flex-1">
          <Input label={t.common.codeLabel} value={code} onChange={(e) => setCode(e.target.value)} required minLength={8} maxLength={8} autoComplete="off" autoCapitalize="characters" />
        </div>
        <Button type="submit" tone="quiet" disabled={look.isPending}>
          {t.common.check}
        </Button>
      </form>
      <div aria-live="polite" className="mt-4">
        <ErrorNote error={look.error} />
        {look.data && (
          <p className="text-lead">
            <strong>{t.progress[look.data.status] ?? look.data.status}</strong>
            <span className="block text-soft">
              {look.data.type && `${t.kinds[look.data.type]}, `}
              {time(look.data.reported_at)}
            </span>
          </p>
        )}
      </div>
    </div>
  );
}
