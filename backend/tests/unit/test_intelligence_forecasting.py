from decimal import Decimal

import pytest

from app.modules.intelligence.twin.forecasting.baselines import (
    naive_forecast,
    rolling_median_forecast,
    rolling_origin_metrics,
    seasonal_naive_forecast,
    select_baseline,
)


def test_naive_and_rolling_median_baselines_use_decimal_values() -> None:
    history = [Decimal("1"), Decimal("2"), Decimal("10")]

    assert naive_forecast(history, 2) == [Decimal("10"), Decimal("10")]
    assert rolling_median_forecast(history, 2) == [Decimal("2"), Decimal("2")]


def test_seasonal_naive_requires_two_complete_periods() -> None:
    with pytest.raises(ValueError, match="Two complete seasonal periods"):
        seasonal_naive_forecast([Decimal("1")] * 12, 1)


def test_rolling_origin_metrics_are_chronological_and_report_error_measures() -> None:
    series = [Decimal("1"), Decimal("2"), Decimal("3")]

    metrics, residuals = rolling_origin_metrics(series, naive_forecast)

    assert metrics.mae == Decimal("1")
    assert metrics.wape == Decimal("1") / Decimal("3")
    assert metrics.smape == Decimal("0.4")
    assert metrics.mase == Decimal("1")
    assert metrics.observations == 1
    assert residuals == [Decimal("1")]


def test_baseline_selection_uses_rolling_origin_error() -> None:
    series = [Decimal("5"), Decimal("5"), Decimal("50"), Decimal("5")]

    selected, _, metrics, _ = select_baseline(series)

    assert selected == "rolling_median_3_v1"
    assert metrics.mae == Decimal("22.5")
