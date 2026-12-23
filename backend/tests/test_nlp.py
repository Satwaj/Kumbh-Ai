import pytest

from app.ai.nlp import ComplaintReader, emergency_type, is_similar
from app.services.container import ARTIFACTS


@pytest.fixture(scope="module")
def reader() -> ComplaintReader:
    return ComplaintReader.load(ARTIFACTS / "complaints.joblib")


@pytest.mark.parametrize(
    ("text", "kind"),
    [
        ("Ramkund pe ek aadmi behosh ho gaya", "medical"),
        ("एक महिला बेहोश हो गई है", "medical"),
        ("एक माणूस बेशुद्ध पडला आहे", "medical"),
        ("someone is DROWNING!!", "medical"),
        ("mandir ke paas aag lag gayi", "security"),
        ("दुकानाला आग लागली", "security"),
        ("gate 3 pe bhagdad mach gayi", "crowd"),
        ("चेंगराचेंगरी झाली आहे", "crowd"),
    ],
)
def test_emergency_words_are_always_critical(reader: ComplaintReader, text: str, kind: str) -> None:
    result = reader.read(text)
    assert (result["type"], result["urgency"]) == (kind, "critical")
    # The rule must hold even when no model is there.
    assert ComplaintReader(None).read(text)["urgency"] == "critical"


def test_an_emergency_word_inside_another_word_does_not_count() -> None:
    assert emergency_type("when is the aagaman ceremony, near the fireplace") is None


def test_unclear_text_goes_to_a_person(reader: ComplaintReader) -> None:
    assert reader.read("asdf qwer")["needs_review"] is True


def test_the_same_complaint_in_other_words_order_is_similar() -> None:
    assert is_similar("toilet bahut ganda hai", "bahut ganda toilet hai yahan")
    assert not is_similar("toilet bahut ganda hai", "peene ka pani nahi aa raha")
