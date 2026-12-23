import type { ComponentProps, ReactNode } from "react";
import { ApiError } from "../../api/client";
import { useText } from "../../i18n/useText";

const box =
  "mt-1.5 block w-full rounded-2xl border border-line bg-card px-4 py-3 text-lg text-ink placeholder:text-soft/70 focus-visible:outline-deep";

type FieldProps = { label: string; help?: string };

export function Input({ label, help, ...input }: FieldProps & ComponentProps<"input">) {
  return (
    <label className="block font-semibold">
      {label}
      <input {...input} className={box} />
      {help && <span className="mt-1 block font-normal text-soft">{help}</span>}
    </label>
  );
}

export function TextArea({ label, help, ...area }: FieldProps & ComponentProps<"textarea">) {
  return (
    <label className="block font-semibold">
      {label}
      <textarea rows={4} {...area} className={box} />
      {help && <span className="mt-1 block font-normal text-soft">{help}</span>}
    </label>
  );
}

export function Select({ label, children, ...select }: FieldProps & ComponentProps<"select">) {
  return (
    <label className="block font-semibold">
      {label}
      <select {...select} className={`${box} min-h-[3.4rem]`}>
        {children}
      </select>
    </label>
  );
}

type ButtonProps = ComponentProps<"button"> & { tone?: "main" | "quiet" };

export function Button({ tone = "main", className = "", type = "button", ...button }: ButtonProps) {
  const look = tone === "main" ? "bg-deep text-card hover:bg-kumkum" : "border-2 border-kumkum text-kumkum hover:bg-sand";
  return <button type={type} {...button} className={`pill ${look} disabled:opacity-60 ${className}`} />;
}

/** Two or three choices next to each other, one of them on. */
export function Choice<K extends string>(props: { label: string; value: K; options: [K, string][]; onChange: (value: K) => void }) {
  return (
    <div role="group" aria-label={props.label} className="flex flex-wrap gap-2">
      {props.options.map(([value, name]) => (
        <button
          key={value}
          type="button"
          aria-pressed={value === props.value}
          onClick={() => props.onChange(value)}
          className="pill bg-sand px-5 text-kumkum hover:bg-line aria-pressed:bg-deep aria-pressed:text-card"
        >
          {name}
        </button>
      ))}
    </div>
  );
}

export function ErrorNote({ error }: { error: Error | null }) {
  const t = useText();
  if (!error) return null;
  const code = error instanceof ApiError ? error.code : "server";
  return (
    <p role="alert" className="rounded-2xl border-l-4 border-critical bg-card px-4 py-3">
      <strong className="block">{t.errors.title}</strong>
      {code === "refused" ? (t.errors.known[error.message] ?? error.message) : t.errors[code]}
    </p>
  );
}

export function Panel({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <div className={`rounded-[var(--radius-block)] bg-card p-[clamp(1.5rem,3vw,2.75rem)] ${className}`}>{children}</div>;
}

/** A code to write down, large enough to read aloud. */
export function CodeCard({ label, code, help }: { label: string; code: string; help: string }) {
  return (
    <div className="rounded-3xl bg-kumkum p-6 text-paper">
      <p>{label}</p>
      <p className="my-1 text-[clamp(2rem,6vw,3.25rem)] font-semibold leading-tight tracking-[0.12em] text-marigold">{code}</p>
      <p>{help}</p>
    </div>
  );
}
