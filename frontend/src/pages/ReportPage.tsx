import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "../api/client";
import type { ReportResult } from "../api/types";
import { Page } from "../components/layout/Page";
import { Button, CodeCard, ErrorNote, Panel, TextArea } from "../components/ui/Form";
import { PlacePicker, type Spot } from "../components/ui/PlacePicker";
import { Tracker } from "../components/ui/Tracker";
import { useDictation } from "../hooks/useDictation";
import { useLanguage } from "../i18n/useText";

export function ReportPage() {
  const { t, language } = useLanguage();
  const [text, setText] = useState("");
  const [spot, setSpot] = useState<Spot | null>(null);
  const report = useMutation({
    mutationFn: () => api<ReportResult>("/complaints", { body: { text, ...(spot && { place: spot.place }) } }),
  });
  const voice = useDictation(language, (words) => setText((old) => `${old} ${words}`.trim().slice(0, 500)));
  const again = () => {
    report.reset();
    setText("");
  };

  return (
    <Page title={t.report.title} lead={t.report.lead} photo="pilgrims">
      <div className="grid items-start gap-4 lg:grid-cols-[1.5fr_1fr]">
        <Panel>
          {report.data ? (
            <div role="status" className="space-y-6">
              <h2 className="display text-[clamp(1.9rem,3vw,3rem)] text-kumkum">{t.report.done}</h2>
              <p className="text-lead">
                {t.report.understood}: <strong>{t.kinds[report.data.type]}</strong>, <strong>{t.urgencies[report.data.urgency]}</strong>
              </p>
              {report.data.needs_review && <p>{t.report.review}</p>}
              <CodeCard label={t.common.code} code={report.data.tracking_code} help={t.common.keepCode} />
              <Button tone="quiet" onClick={again}>
                {t.report.another}
              </Button>
            </div>
          ) : (
            <form
              className="space-y-5"
              onSubmit={(event) => {
                event.preventDefault();
                report.mutate();
              }}
            >
              <TextArea label={t.report.text} placeholder={t.report.example} value={text} onChange={(e) => setText(e.target.value)} required minLength={3} maxLength={500} />
              {voice.canListen && (
                <div className="space-y-2">
                  <Button tone="quiet" aria-pressed={voice.listening} onClick={voice.listening ? voice.stop : voice.start}>
                    {voice.listening ? t.report.stopSpeaking : t.report.speak}
                  </Button>
                  <p role="status" className={voice.listening || voice.problem ? "font-semibold" : "text-soft"}>
                    {voice.listening ? t.report.listening : voice.problem ? t.report.speakProblems[voice.problem] : t.report.speakHelp}
                  </p>
                </div>
              )}
              <PlacePicker label={t.report.where} value={spot} onChange={setSpot} />
              <ErrorNote error={report.error} />
              <Button type="submit" disabled={report.isPending || !spot}>
                {report.isPending ? t.common.sending : t.common.send}
              </Button>
            </form>
          )}
        </Panel>
        <Panel className="!bg-sand">
          <Tracker title={t.report.trackTitle} path={(code) => `/complaints/${code}`} />
        </Panel>
      </div>
    </Page>
  );
}
