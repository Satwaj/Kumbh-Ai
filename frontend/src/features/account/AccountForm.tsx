import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "../../api/client";
import type { Account } from "../../api/types";
import { Button, ErrorNote, Input } from "../../components/ui/Form";
import { useText } from "../../i18n/useText";

export function AccountForm({ canSignUp = true }: { canSignUp?: boolean }) {
  const t = useText();
  const client = useQueryClient();
  const [isNew, setIsNew] = useState(false);
  const enter = useMutation({
    mutationFn: (form: FormData) =>
      api<Account>(isNew ? "/auth/register" : "/auth/login", { body: Object.fromEntries(form) }),
    onSuccess: (account) => client.setQueryData(["account"], account),
  });
  return (
    <form
      className="space-y-5"
      onSubmit={(event) => {
        event.preventDefault();
        enter.mutate(new FormData(event.currentTarget));
      }}
    >
      {isNew && <Input label={t.account.name} name="name" required maxLength={80} autoComplete="name" />}
      <Input label={t.account.email} name="email" type="email" required maxLength={200} autoComplete="email" />
      <Input
        label={t.account.password}
        name="password"
        type="password"
        required
        minLength={isNew ? 8 : 1}
        maxLength={128}
        autoComplete={isNew ? "new-password" : "current-password"}
        help={isNew ? t.account.passwordHelp : undefined}
      />
      <ErrorNote error={enter.error} />
      <div className="flex flex-wrap gap-3">
        <Button type="submit" disabled={enter.isPending}>
          {isNew ? t.account.signUp : t.account.signIn}
        </Button>
        {canSignUp && (
          <Button
            tone="quiet"
            onClick={() => {
              setIsNew(!isNew);
              enter.reset();
            }}
          >
            {isNew ? t.account.toSignIn : t.account.toSignUp}
          </Button>
        )}
      </div>
    </form>
  );
}
