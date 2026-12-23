"""Train the complaint AI. Run from backend/:  python -m ml.train_complaints"""

import csv
import json
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline, make_union

from app.ai.nlp import ComplaintReader, normal
from app.core.clock import now
from ml.complaint_examples import training_rows

HERE = Path(__file__).parent
TEST_FILE = HERE / "data" / "complaints_test.csv"  # columns: text,type,urgency
MIN_TEST_ROWS = 100


def new_model():
    # Pieces of words handle spellings such as "bheed" and "bhid". The word pattern is written
    # out because the default one breaks Devanagari words at their vowel signs.
    parts = make_union(
        TfidfVectorizer(token_pattern=r"[^\s]+", ngram_range=(1, 2), sublinear_tf=True),  # noqa: S106
        TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True),
    )
    return make_pipeline(
        parts, LogisticRegression(alpha=0.05, max_iter=2000, class_weight="balanced")
    )


def evaluate(models: dict) -> dict:
    if not TEST_FILE.exists():
        return {"status": "Not evaluated yet", "why": "the hand-written test file is missing"}
    with TEST_FILE.open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    if len(rows) < MIN_TEST_ROWS:
        return {"status": "Not evaluated yet", "why": f"needs {MIN_TEST_ROWS} test rows"}
    reader = ComplaintReader(models)
    answers = [reader.read(row["text"]) for row in rows]

    def share(name: str) -> float:
        right = sum(a[name] == r[name] for a, r in zip(answers, rows, strict=True))
        return round(right / len(rows), 3)

    return {
        "status": "evaluated",
        "test_rows": len(rows),
        "type_accuracy": share("type"),
        "urgency_accuracy": share("urgency"),
    }


def main() -> None:
    rows = training_rows()
    texts = [normal(text) for text, _, _ in rows]
    models = {
        "type": new_model().fit(texts, [kind for _, kind, _ in rows]),
        "urgency": new_model().fit(texts, [urgency for _, _, urgency in rows]),
    }
    out = HERE / "artifacts"
    joblib.dump(models, out / "complaints.joblib", compress=3)
    report = {"trained_at": now().isoformat(), "training_rows": len(rows), **evaluate(models)}
    (out / "complaints_metrics.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
