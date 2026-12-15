from decimal import Decimal

from app.modules.intelligence.guardian.events import classify_amount


def test_event_assessment_stays_unknown_with_insufficient_baseline() -> None:
    classification, robust_z, median, mad = classify_amount(Decimal("100"), [Decimal("10")] * 9)

    assert classification == "UNKNOWN"
    assert robust_z is None
    assert median is None
    assert mad is None


def test_event_assessment_uses_robust_personal_deviation() -> None:
    history = [Decimal("10"), Decimal("11"), Decimal("9"), Decimal("10")] * 3

    classification, robust_z, median, mad = classify_amount(Decimal("100"), history)

    assert classification == "HIGH_RISK"
    assert robust_z is not None and robust_z > Decimal("3.5")
    assert median == Decimal("10")
    assert mad == Decimal("0.5")


def test_event_assessment_does_not_infer_safety_from_zero_variation() -> None:
    classification, robust_z, median, mad = classify_amount(Decimal("100"), [Decimal("10")] * 10)

    assert classification == "UNKNOWN"
    assert robust_z is None
    assert median == Decimal("10")
    assert mad == Decimal("0")
