import { createContext, use, useEffect, useState, type ReactNode } from "react";
import { en, type Text } from "./en";
import { hi } from "./hi";
import { mr } from "./mr";

const texts = { en, hi, mr };
export type Language = keyof typeof texts;
export const languages: { code: Language; short: string; name: string }[] = [
  { code: "en", short: "EN", name: "English" },
  { code: "hi", short: "हि", name: "हिन्दी" },
  { code: "mr", short: "म", name: "मराठी" },
];

type Value = { t: Text; language: Language; setLanguage: (language: Language) => void };
const LanguageContext = createContext<Value | null>(null);

function savedLanguage(): Language {
  const saved = localStorage.getItem("language");
  return languages.find(({ code }) => code === saved)?.code ?? "en";
}

export function LanguageProvider({ children }: { children: ReactNode }) {
  const [language, setLanguage] = useState(savedLanguage);
  useEffect(() => {
    document.documentElement.lang = language;
    localStorage.setItem("language", language);
  }, [language]);
  return <LanguageContext value={{ language, setLanguage, t: texts[language] }}>{children}</LanguageContext>;
}

/** The staff area is in English only, whatever language the public app was left in. */
export function EnglishOnly({ children }: { children: ReactNode }) {
  useEffect(() => {
    const before = document.documentElement.lang;
    document.documentElement.lang = "en";
    return () => {
      document.documentElement.lang = before;
    };
  }, []);
  return <LanguageContext value={{ language: "en", setLanguage: () => {}, t: en }}>{children}</LanguageContext>;
}

export function useLanguage(): Value {
  const value = use(LanguageContext);
  if (!value) throw new Error("useLanguage needs a LanguageProvider above it");
  return value;
}

export const useText = () => useLanguage().t;

/** Puts values into a text: fill("Join {zone}", { zone: "Ramkund" }). */
export const fill = (text: string, values: Record<string, string | number>) =>
  text.replace(/\{(\w+)\}/g, (whole, key: string) => String(values[key] ?? whole));

/** A zone's name in the chosen language, or the stored name for a zone we have no text for. */
export const zoneName = (t: Text, zone: { zone_id: string; name: string }) => t.zones[zone.zone_id] ?? zone.name;
