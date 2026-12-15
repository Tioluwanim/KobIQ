"""Cash-flow forecasts over confirmed KobIQ payments, not total personal spending."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.intelligence.storage.models import (
    IntelligenceFinancialEvent,
    IntelligencePipelineRun,
)
from app.modules.intelligence.twin.forecasting.baselines import (
    rolling_origin_metrics,
    select_baseline,
)

LAGOS = ZoneInfo("Africa/Lagos")


def _next_month(value: date) -> date:
    if value.month == 12:
        return date(value.year + 1, 1, 1)
    return date(value.year, value.month + 1, 1)


def _month_index(value: date) -> int:
    return value.year * 12 + value.month - 1


def _month_from_index(index: int) -> date:
    return date(index // 12, index % 12 + 1, 1)


def _quantile(values: list[Decimal], probability: Decimal) -> Decimal:
    ordered = sorted(values)
    position = max(0, min(len(ordered) - 1, int((len(ordered) - 1) * probability)))
    return ordered[position]


async def forecast_platform_payments(
    session: AsyncSession, user_id: UUID, *, horizon_months: int
) -> dict[str, Any]:
    now = datetime.now(UTC)
    current_month = now.astimezone(LAGOS).date().replace(day=1)
    first_month = date(current_month.year - 2, current_month.month, 1)
    start_utc = datetime.combine(first_month, datetime.min.time(), tzinfo=LAGOS).astimezone(UTC)
    end_utc = datetime.combine(current_month, datetime.min.time(), tzinfo=LAGOS).astimezone(UTC)
    events = list(
        await session.scalars(
            select(IntelligenceFinancialEvent).where(
                IntelligenceFinancialEvent.user_id == user_id,
                IntelligenceFinancialEvent.source_id == "platform.payments",
                IntelligenceFinancialEvent.status == "SUCCEEDED",
                IntelligenceFinancialEvent.direction == "OUTFLOW",
                IntelligenceFinancialEvent.amount.is_not(None),
                IntelligenceFinancialEvent.occurred_at >= start_utc,
                IntelligenceFinancialEvent.occurred_at < end_utc,
            )
        )
    )

    months: list[date] = []
    monthly_totals: dict[date, Decimal] = {}
    for event in events:
        if event.occurred_at is None or event.amount is None:
            continue
        event_month = event.occurred_at.astimezone(LAGOS).date().replace(day=1)
        monthly_totals[event_month] = monthly_totals.get(event_month, Decimal("0")) + event.amount

    if monthly_totals:
        first_observed = min(monthly_totals, key=_month_index)
        last_observed = max(monthly_totals, key=_month_index)
        # A missing month within this complete internal platform ledger means no KobIQ payment.
        months = [
            _month_from_index(index)
            for index in range(_month_index(first_observed), _month_index(last_observed) + 1)
        ]
    series = [monthly_totals.get(month, Decimal("0")) for month in months]
    minimum_observations = 3
    last_pipeline_run = await session.scalar(
        select(IntelligencePipelineRun)
        .where(
            IntelligencePipelineRun.user_id == user_id,
            IntelligencePipelineRun.source_id == "internal.kobiq",
            IntelligencePipelineRun.status == "SUCCEEDED",
        )
        .order_by(IntelligencePipelineRun.completed_at.desc())
        .limit(1)
    )
    pipeline_fresh = (
        last_pipeline_run is not None
        and last_pipeline_run.completed_at is not None
        and now - last_pipeline_run.completed_at <= timedelta(days=30)
    )
    latest_observation = max(
        (event.occurred_at for event in events if event.occurred_at is not None),
        default=None,
    )
    result: dict[str, Any] = {
        "series_kind": "confirmed_kobiq_payment_outflows",
        "currency": "NGN",
        "forecast_horizon_months": horizon_months,
        "generated_at": now.isoformat(),
        "source_period": {
            "from": months[0].isoformat() if months else None,
            "to": months[-1].isoformat() if months else None,
            "observation_count": len(series),
        },
        "data_freshness": {
            "latest_observation_at": (
                latest_observation.isoformat() if latest_observation is not None else None
            ),
            "pipeline_last_completed_at": (
                last_pipeline_run.completed_at.isoformat()
                if last_pipeline_run and last_pipeline_run.completed_at
                else None
            ),
            "is_complete_history": pipeline_fresh,
            "scope_note": (
                "This covers confirmed KobIQ payment orders only; it is not total income, "
                "bank activity or personal spending."
            ),
        },
        "model_id": None,
        "model_version": None,
        "baseline_model": "naive_last_month_v1",
        "predictions": [],
        "evaluation": {
            "method": "rolling_origin_one_step_ahead",
            "metrics": None,
            "baseline_metrics": None,
            "interval_coverage": None,
            "note": "Metrics are unavailable until enough chronological observations exist.",
        },
        "uncertainty": "UNKNOWN",
        "missing_information": [],
        "assumptions": [
            "The forecast describes only confirmed KobIQ payment outflows.",
            "Predictions are not confirmed future balances or a full spending forecast.",
        ],
    }

    next_month = current_month
    prediction_months = []
    for _ in range(horizon_months):
        next_month = _next_month(next_month)
        prediction_months.append(next_month)

    if len(series) < minimum_observations or not pipeline_fresh:
        missing_information = []
        if len(series) < minimum_observations:
            missing_information.append(
                f"At least {minimum_observations} complete monthly observations are required."
            )
        if not pipeline_fresh:
            missing_information.append(
                "Refresh the Twin to verify that the internal payment history is current."
            )
        result["missing_information"] = missing_information
        result["predictions"] = [
            {
                "period": month.isoformat(),
                "predicted_value": None,
                "lower_bound": None,
                "upper_bound": None,
                "status": "INSUFFICIENT_DATA",
            }
            for month in prediction_months
        ]
        return result

    model_id, forecast_fn, metrics, baseline_metrics = select_baseline(series)
    points = forecast_fn(series, horizon_months)
    _, residuals = rolling_origin_metrics(series, forecast_fn)
    interval_radius = _quantile(residuals, Decimal("0.9")) if len(residuals) >= 5 else None
    result["model_id"] = model_id
    result["model_version"] = model_id
    result["evaluation"] = {
        "method": "rolling_origin_one_step_ahead",
        "metrics": metrics.as_dict(),
        "baseline_metrics": baseline_metrics.as_dict(),
        "interval_coverage": None,
        "note": (
            "Historical absolute residual spread is not a calibrated prediction interval."
            if interval_radius is not None
            else "Too few backtest residuals for bounds; interval coverage is not established."
        ),
    }
    result["uncertainty"] = "MODERATE" if len(series) >= 12 else "LOW"
    result["predictions"] = [
        {
            "period": month.isoformat(),
            "predicted_value": str(value),
            "lower_bound": (
                str(max(Decimal("0"), value - interval_radius))
                if interval_radius is not None
                else None
            ),
            "upper_bound": (str(value + interval_radius) if interval_radius is not None else None),
            "status": "PREDICTED",
        }
        for month, value in zip(prediction_months, points, strict=True)
    ]
    return result
