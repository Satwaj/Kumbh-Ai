import { useCallback, useEffect, useRef, useState } from "react";
import type { Language } from "../i18n/useText";

// TypeScript has no types for this browser feature yet, so only the parts we use are written here.
type Recogniser = {
  lang: string;
  interimResults: boolean;
  onresult: (event: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void;
  onerror: (event: { error: string }) => void;
  onend: () => void;
  start: () => void;
  abort: () => void;
  stop: () => void;
};
type Maker = new () => Recogniser;
const host = window as unknown as { SpeechRecognition?: Maker; webkitSpeechRecognition?: Maker };
const Recognition = host.SpeechRecognition ?? host.webkitSpeechRecognition;

const VOICE: Record<Language, string> = { en: "en-IN", hi: "hi-IN", mr: "mr-IN" };
export type DictationProblem = "blocked" | "nothing" | "failed";

/** Speech to text by the browser itself. We never receive the sound, only the words. */
export function useDictation(language: Language, onText: (text: string) => void) {
  const [listening, setListening] = useState(false);
  const [problem, setProblem] = useState<DictationProblem | null>(null);
  const running = useRef<Recogniser | null>(null);
  const tell = useRef(onText);
  tell.current = onText;

  useEffect(() => () => running.current?.abort(), []);

  const start = useCallback(() => {
    if (!Recognition || running.current) return;
    const recogniser = new Recognition();
    recogniser.lang = VOICE[language];
    recogniser.interimResults = false;
    recogniser.onresult = ({ results }) => tell.current(Array.from(results, (result) => result[0]?.transcript ?? "").join(" ").trim());
    recogniser.onerror = ({ error }) => {
      if (error === "aborted") return;
      setProblem(error === "not-allowed" || error === "service-not-allowed" || error === "audio-capture" ? "blocked" : error === "no-speech" ? "nothing" : "failed");
    };
    recogniser.onend = () => {
      running.current = null;
      setListening(false);
    };
    setProblem(null);
    running.current = recogniser;
    try {
      recogniser.start();
      setListening(true);
    } catch {
      running.current = null;
      setProblem("failed");
    }
  }, [language]);

  return { canListen: Boolean(Recognition), listening, problem, start, stop: () => running.current?.stop() };
}
