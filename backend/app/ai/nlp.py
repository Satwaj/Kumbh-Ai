"""Turns a complaint in English, Hindi, Marathi or Hinglish into a type and an urgency."""

import re
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

import joblib

TYPES = [
    "crowd", "traffic", "medical", "security", "sanitation", "water", "electricity",
    "infrastructure", "other",
]  # fmt: skip
URGENCIES = ["low", "medium", "high", "critical"]
REVIEW_BELOW = 0.45
GUESS_BELOW = 0.25

# Emergency words always win over the model. Each one also says what kind of help is needed.
EMERGENCY = {
    "medical": [
        "unconscious", "fainted", "not breathing", "heart attack", "drowning", "drowned",
        "drown", "heavy bleeding", "behosh", "behoshi", "doob raha", "doob rahi", "doob gaya",
        "doob gayi", "dub raha", "saans nahi", "dil ka daura", "budat aahe", "budala",
        "बेहोश", "बेशुद्ध", "डूब रहा", "डूब रही", "डूब गया", "डूब गई", "बुडत", "बुडाला", "बुडाली",
        "सांस नहीं", "साँस नहीं", "श्वास घेत नाही", "दिल का दौरा", "हृदयविकाराचा झटका",
    ],
    "crowd": [
        "stampede", "crushed", "bhagdad", "bhagdar", "chengrachengri", "भगदड़", "भगदड",
        "चेंगराचेंगरी", "चेंगरा",
    ],
    "security": [
        "fire", "burning", "explosion", "blast", "bomb", "aag", "aag lagi", "visphot",
        "आग", "विस्फोट", "धमाका", "स्फोट", "बम", "बॉम्ब",
    ],
}  # fmt: skip


def normal(text: str) -> str:
    text = unicodedata.normalize("NFC", text).lower()
    # Zero-width marks change how Devanagari looks but not what it says.
    text = text.replace("\u200c", "").replace("\u200d", "")
    return re.sub(r"[\s.,!?;:।\"'()\-]+", " ", text).strip()


def emergency_type(text: str) -> str | None:
    padded = f" {normal(text)} "
    for kind, words in EMERGENCY.items():
        if any(f" {normal(word)} " in padded for word in words):
            return kind
    return None


def is_similar(a: str, b: str) -> bool:
    a, b = (" ".join(sorted(normal(text).split())) for text in (a, b))
    return SequenceMatcher(None, a, b).ratio() >= 0.6


class ComplaintReader:
    def __init__(self, models: dict | None) -> None:
        self._models = models

    @classmethod
    def load(cls, path: Path) -> "ComplaintReader":
        return cls(joblib.load(path) if path.exists() else None)

    @property
    def is_ready(self) -> bool:
        return self._models is not None

    def read(self, text: str) -> dict:
        kind, urgency, confidence = "other", "medium", 0.0
        if self._models:
            words = [normal(text)]
            chances = self._models["type"].predict_proba(words)[0]
            kind = str(self._models["type"].classes_[chances.argmax()])
            confidence = round(float(chances.max()), 2)
            urgency = str(self._models["urgency"].predict(words)[0])
        danger = emergency_type(text)
        if danger:
            kind, urgency = danger, "critical"
        elif confidence < GUESS_BELOW:
            kind = "other"
        return {
            "type": kind,
            "urgency": urgency,
            "confidence": confidence,
            "emergency_word": danger is not None,
            "needs_review": confidence < REVIEW_BELOW,
        }
