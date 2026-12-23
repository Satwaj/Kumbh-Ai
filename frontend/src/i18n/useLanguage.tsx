import { createContext, use, useEffect, useState, type ReactNode } from "react";
import { en, type Text } from "./en";
import { hi } from "./hi";
import { mr } from "./mr";

const texts = { en, hi, mr };
export type Language = keyof typeof texts;
export const languages: { code: Language; name: string }[] = [
  { code: "en", name: "English" },
  { code: "hi", name: "हिन्दी" },
  { code: "mr", name: "मराठी" },
];

type Value = { language: Language; setLanguage: (language: Language) => void; t: Text };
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

export function useLanguage(): Value {
  const value = use(LanguageContext);
  if (!value) throw new Error("useLanguage needs a LanguageProvider above it");
  return value;
}
