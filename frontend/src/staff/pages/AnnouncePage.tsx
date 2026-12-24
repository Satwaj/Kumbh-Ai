import { useEffect, useState } from "react";
import { Select, TextArea } from "../../components/ui/Form";
import { LevelMark } from "../../components/ui/LevelMark";
import { en } from "../../i18n/en";
import { hi } from "../../i18n/hi";
import { mr } from "../../i18n/mr";
import { fill, languages, type Language } from "../../i18n/useText";
import { apart, distance } from "../../lib/geo";
import { announcements, type AnnouncementKind } from "../announcements";
import type { ZoneState } from "../types";
import { Card, PageTitle, Simulated, Small } from "../ui";
import { useLive } from "../useStaffData";

const zoneNames = { en: en.zones, hi: hi.zones, mr: mr.zones };
const ENGLISH_NAME = { en: "English", hi: "Hindi", mr: "Marathi" };
const WALK = 5000;

/** The other zones, nearest first. */
const around = (zone: ZoneState, zones: ZoneState[]) =>
  zones
    .filter((item) => item.zone_id !== zone.zone_id)
    .map((item) => ({ ...item, metres: apart(zone.centre!, item.centre!) }))
    .sort((a, b) => a.metres - b.metres);

/** A calm place people can really walk to. An empty ghat 30 km away helps nobody. */
const calmNearby = (zone: ZoneState, zones: ZoneState[]) =>
  around(zone, zones)
    .filter((item) => item.metres <= WALK && item.level === "low")
    .sort((a, b) => a.people! / a.safe_capacity - b.people! / b.safe_capacity)[0];

/** What an officer would most likely say about a zone at this level. */
function usual(zone: ZoneState, zones: ZoneState[]): AnnouncementKind {
  if (zone.level === "critical" || zone.level === "high") return calmNearby(zone, zones) ? "full" : "wait";
  return zone.level === "moderate" ? "slow" : "calm";
}

/** The voices of this computer. Browsers load the list a moment after the page opens. */
function useVoices() {
  const [voices, setVoices] = useState<SpeechSynthesisVoice[]>([]);
  useEffect(() => {
    if (!("speechSynthesis" in window)) return;
    const load = () => setVoices(speechSynthesis.getVoices());
    load();
    speechSynthesis.addEventListener("voiceschanged", load);
    return () => {
      speechSynthesis.removeEventListener("voiceschanged", load);
      speechSynthesis.cancel();
    };
  }, []);
  return (language: Language) => voices.find((voice) => voice.lang.replace("_", "-").toLowerCase().startsWith(`${language}-`));
}

function Draft({ language, name, start, voice }: { language: Language; name: string; start: string; voice: SpeechSynthesisVoice | undefined }) {
  const [text, setText] = useState(start);
  const [copied, setCopied] = useState(false);
  const speak = () => {
    speechSynthesis.cancel();
    const speech = new SpeechSynthesisUtterance(text);
    speech.voice = voice!;
    speech.lang = voice!.lang;
    speech.rate = 0.9;
    speechSynthesis.speak(speech);
  };
  const copy = async () => {
    await navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };
  return (
    <Card>
      <TextArea label={name} lang={language} rows={5} value={text} maxLength={500} onChange={(event) => setText(event.target.value)} />
      <div className="mt-3 flex flex-wrap items-center gap-2">
        <Small tone="main" disabled={!text.trim()} onClick={() => void copy()}>
          {copied ? "Copied" : "Copy"}
        </Small>
        {voice ? (
          <Small disabled={!text.trim()} onClick={speak}>
            Listen
          </Small>
        ) : (
          <span className="text-soft">This computer has no {ENGLISH_NAME[language]} voice.</span>
        )}
      </div>
    </Card>
  );
}

export function AnnouncePage() {
  const zones = useLive().data?.zones.filter((zone) => zone.centre) ?? [];
  const voiceFor = useVoices();
  const [zoneId, setZoneId] = useState<string | null>(null);
  const [kind, setKind] = useState<AnnouncementKind | null>(null);
  const [otherId, setOtherId] = useState<string | null>(null);

  const worst = [...zones].sort((a, b) => (b.score ?? -1) - (a.score ?? -1))[0];
  const choose = (next: ZoneState) => {
    setZoneId(next.zone_id);
    setKind(usual(next, zones));
    setOtherId((calmNearby(next, zones) ?? around(next, zones)[0])?.zone_id ?? null);
  };
  // Fixed at the first look: words must not change under an officer who is reading them out.
  useEffect(() => {
    if (!zoneId && worst) choose(worst);
  });
  const zone = zones.find((item) => item.zone_id === zoneId);

  if (!zone || !kind) return <p>Loading</p>;
  const other = zones.find((item) => item.zone_id === otherId);
  const needsOther = kind === "full";
  return (
    <>
      <PageTitle title="Announcements" lead="Ready words for the loudspeaker in three languages. Read them, change them if needed, then say them yourself. Nothing is sent from here.">
        {zone.mode === "simulated" && <Simulated />}
      </PageTitle>
      <Card className="mb-4">
        <div className="grid gap-4 md:grid-cols-3">
          <Select
            label="Place"
            value={zone.zone_id}
            onChange={(event) => choose(zones.find((item) => item.zone_id === event.target.value)!)}
          >
            {zones.map((item) => (
              <option key={item.zone_id} value={item.zone_id}>
                {item.name}
              </option>
            ))}
          </Select>
          <Select label="Message" value={kind} onChange={(event) => setKind(event.target.value as AnnouncementKind)}>
            {Object.entries(announcements).map(([key, { name }]) => (
              <option key={key} value={key}>
                {name}
              </option>
            ))}
          </Select>
          {needsOther && (
            <Select label="Where to go instead" value={otherId ?? ""} onChange={(event) => setOtherId(event.target.value)}>
              {around(zone, zones).map((item) => (
                <option key={item.zone_id} value={item.zone_id}>
                  {item.name}, {distance(item.metres)}
                </option>
              ))}
            </Select>
          )}
        </div>
        <p className="mt-4 flex flex-wrap items-center gap-x-6 gap-y-2">
          <span className="flex items-center gap-2">
            {zone.name} now <LevelMark level={zone.level} />
          </span>
          {needsOther && other && (
            <span className="flex items-center gap-2">
              {other.name} now <LevelMark level={other.level} /> {apart(zone.centre!, other.centre!) > WALK && <strong>Too far to walk</strong>}
            </span>
          )}
        </p>
      </Card>
      <div className="grid gap-4 xl:grid-cols-3">
        {languages.map(({ code, name }) => {
          const place = (id: string | null) => (id && zoneNames[code][id]) || "";
          const text = fill(announcements[kind].text[code], { zone: place(zone.zone_id), other: place(otherId) });
          // A new choice makes a new draft. The key throws the old words away.
          return <Draft key={text} language={code} name={name} start={text} voice={voiceFor(code)} />;
        })}
      </div>
    </>
  );
}
