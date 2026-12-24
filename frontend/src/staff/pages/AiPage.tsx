import { ErrorNote } from "../../components/ui/Form";
import { Card, count, PageTitle } from "../ui";
import { useStaff } from "../useStaffData";

type Errors = { mae: number; rmse: number };
type Forecast = {
  status?: string;
  trained_at?: string;
  train_days?: number;
  test_days?: number;
  test_rows?: number;
  horizons?: Record<string, { model: Errors; baseline: Errors; model_is_better: boolean }>;
};
type Complaints = { status: string; why?: string; training_rows?: number; test_rows?: number; type_accuracy?: number; urgency_accuracy?: number };

const percent = (share: number) => `${(share * 100).toFixed(1)}%`;
const cell = "border-b border-line py-2.5 pr-5 text-left";

export function AiPage() {
  const results = useStaff<{ forecast: Forecast; complaints: Complaints }>(["ml"], "/ml/metrics");
  const { forecast, complaints } = results.data ?? {};
  return (
    <>
      <PageTitle title="AI results" lead="These numbers come straight from the files our training scripts wrote. Nobody typed them in." />
      <ErrorNote error={results.error} />
      <div className="grid gap-4 xl:grid-cols-[1.4fr_1fr]">
        {forecast && (
          <Card title="Crowd forecast">
            {forecast.horizons ? (
              <>
                <p className="mb-4 max-w-[70ch]">
                  How far off the forecast was, on average, as a share of a zone's safe limit. Beside it is the simplest guess: "the crowd stays the same".
                </p>
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[34rem] tabular-nums">
                    <thead className="text-soft">
                      <tr>
                        {["Minutes ahead", "Our model", "Simple guess", "Model, large errors (RMSE)", "Better?"].map((name) => (
                          <th key={name} scope="col" className={`${cell} font-medium`}>
                            {name}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {Object.entries(forecast.horizons).map(([minutes, { model, baseline, model_is_better }]) => (
                        <tr key={minutes}>
                          <th scope="row" className={`${cell} text-lg font-semibold`}>
                            {minutes}
                          </th>
                          <td className={`${cell} text-lg font-semibold text-deep`}>{percent(model.mae)}</td>
                          <td className={cell}>{percent(baseline.mae)}</td>
                          <td className={cell}>{percent(model.rmse)}</td>
                          <td className={cell}>{model_is_better ? "Yes" : "No"}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <p className="mt-4 max-w-[70ch]">
                  Trained on {forecast.train_days} simulated days and tested on {forecast.test_days} other days it never saw ({count(forecast.test_rows)} moments).{" "}
                  <strong>This proves the method, not how well it works on a real crowd.</strong>
                </p>
              </>
            ) : (
              <p>{forecast.status}</p>
            )}
          </Card>
        )}
        {complaints && (
          <Card title="Complaint AI">
            {complaints.type_accuracy !== undefined ? (
              <p className="text-lg">
                Right type in <strong>{percent(complaints.type_accuracy)}</strong> and right urgency in <strong>{percent(complaints.urgency_accuracy ?? 0)}</strong> of {complaints.test_rows} sentences the team
                wrote by hand.
              </p>
            ) : (
              <>
                <p className="text-2xl font-semibold text-kumkum">{complaints.status}</p>
                {complaints.why && <p className="mt-1">Reason: {complaints.why}.</p>}
              </>
            )}
            {complaints.training_rows && <p className="mt-3 text-soft">Learnt from {complaints.training_rows} example sentences.</p>}
            <p className="mt-3">Emergency words such as "behosh", "aag" and "bhagdad" always make a report critical, whatever the model thinks.</p>
          </Card>
        )}
        <Card title="Face comparison" className="xl:col-span-2">
          <p className="max-w-[80ch]">
            Uses the ready-made YuNet and SFace models. We have not measured their accuracy on our own photos. They are weaker for children and for old photos, so an officer confirms every match.
          </p>
        </Card>
      </div>
    </>
  );
}
