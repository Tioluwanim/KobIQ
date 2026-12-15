"""Small, deterministic forecasting baselines and chronological evaluation metrics."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from decimal import Decimal
from itertools import pairwise

ForecastFunction = Callable[[Sequence[Decimal], int], list[Decimal]]


@dataclass(frozen=True)
class ForecastMetrics:
    mae: Decimal | None
    wape: Decimal | None
    smape: Decimal | None
    mase: Decimal | None
    observations: int

    def as_dict(self) -> dict[str, str | int | None]:
        return {
            "mae": None if self.mae is None else str(self.mae),
            "wape": None if self.wape is None else str(self.wape),
            "smape": None if self.smape is None else str(self.smape),
            "mase": None if self.mase is None else str(self.mase),
            "observations": self.observations,
        }


def naive_forecast(history: Sequence[Decimal], horizon: int) -> list[Decimal]:
    if not history:
        raise ValueError("At least one observation is required")
    if horizon < 1:
        raise ValueError("horizon must be positive")
    return [history[-1]] * horizon


def rolling_median_forecast(
    history: Sequence[Decimal], horizon: int, *, window: int = 3
) -> list[Decimal]:
    if not history:
        raise ValueError("At least one observation is required")
    if horizon < 1 or window < 1:
        raise ValueError("horizon and window must be positive")
    recent = sorted(history[-window:])
    middle = len(recent) // 2
    if len(recent) % 2:
        estimate = recent[middle]
    else:
        estimate = (recent[middle - 1] + recent[middle]) / Decimal("2")
    return [estimate] * horizon


def seasonal_naive_forecast(
    history: Sequence[Decimal], horizon: int, *, period: int = 12
) -> list[Decimal]:
    if period < 1 or len(history) < period * 2:
        raise ValueError("Two complete seasonal periods are required")
    if horizon < 1:
        raise ValueError("horizon must be positive")
    return [history[-period + (index % period)] for index in range(horizon)]


def rolling_origin_metrics(
    series: Sequence[Decimal],
    forecast: ForecastFunction,
    *,
    minimum_training_size: int = 2,
) -> tuple[ForecastMetrics, list[Decimal]]:
    """Evaluate one step ahead at each chronological origin; never shuffle time series."""
    if minimum_training_size < 1:
        raise ValueError("minimum_training_size must be positive")
    absolute_errors: list[Decimal] = []
    actuals: list[Decimal] = []
    predictions: list[Decimal] = []
    scaled_errors: list[Decimal] = []
    for origin in range(minimum_training_size, len(series)):
        training = series[:origin]
        actual = series[origin]
        predicted = forecast(training, 1)[0]
        error = abs(actual - predicted)
        absolute_errors.append(error)
        actuals.append(actual)
        predictions.append(predicted)
        in_sample_differences = [
            abs(current - previous) for previous, current in pairwise(training)
        ]
        scale = (
            sum(in_sample_differences, Decimal("0")) / Decimal(len(in_sample_differences))
            if in_sample_differences
            else Decimal("0")
        )
        if scale:
            scaled_errors.append(error / scale)

    if not absolute_errors:
        return ForecastMetrics(None, None, None, None, 0), []

    count = Decimal(len(absolute_errors))
    mae = sum(absolute_errors, Decimal("0")) / count
    total_actual = sum((abs(value) for value in actuals), Decimal("0"))
    wape = sum(absolute_errors, Decimal("0")) / total_actual if total_actual else None
    smape_terms = []
    for actual, predicted, error in zip(actuals, predictions, absolute_errors, strict=True):
        denominator = abs(actual) + abs(predicted)
        smape_terms.append(Decimal("0") if denominator == 0 else Decimal("2") * error / denominator)
    smape = sum(smape_terms, Decimal("0")) / count
    mase = sum(scaled_errors, Decimal("0")) / Decimal(len(scaled_errors)) if scaled_errors else None
    return ForecastMetrics(mae, wape, smape, mase, len(absolute_errors)), absolute_errors


def select_baseline(
    series: Sequence[Decimal],
) -> tuple[str, ForecastFunction, ForecastMetrics, ForecastMetrics]:
    """Choose the lowest chronological MAE, with naive as the stable tie-breaker."""
    minimum_training_size = 24 if len(series) >= 24 else 2
    naive_metrics, _ = rolling_origin_metrics(
        series, naive_forecast, minimum_training_size=minimum_training_size
    )
    candidates: list[tuple[str, ForecastFunction, ForecastMetrics]] = [
        ("naive_last_month_v1", naive_forecast, naive_metrics),
        (
            "rolling_median_3_v1",
            rolling_median_forecast,
            rolling_origin_metrics(
                series,
                rolling_median_forecast,
                minimum_training_size=minimum_training_size,
            )[0],
        ),
    ]
    if len(series) >= 24:
        candidates.append(
            (
                "seasonal_naive_12_v1",
                seasonal_naive_forecast,
                rolling_origin_metrics(
                    series,
                    lambda values, horizon: seasonal_naive_forecast(values, horizon, period=12),
                    minimum_training_size=minimum_training_size,
                )[0],
            )
        )
    usable = [item for item in candidates if item[2].mae is not None]
    selected = min(usable, key=lambda item: item[2].mae or Decimal("Infinity"))
    return selected[0], selected[1], selected[2], naive_metrics
