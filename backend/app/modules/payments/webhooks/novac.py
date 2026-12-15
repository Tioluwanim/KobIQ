"""Idempotent Novac webhook receiver."""

import hashlib
import json
import logging
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.dependencies import SessionDep, SettingsDep
from app.core.exceptions import PermissionDeniedError
from app.modules.payments import service
from app.modules.payments.models import PaymentEvent, PaymentOrder
from app.modules.payments.reconciliation import service as reconciliation

router = APIRouter(prefix="/webhooks", tags=["webhooks"])
logger = logging.getLogger(__name__)


def _source_ip(request: Request, forwarded_allow_ips: list[str]) -> str:
    peer = request.client.host if request.client else ""
    if peer not in forwarded_allow_ips:
        return peer
    forwarded = request.headers.get("X-Forwarded-For", "")
    if forwarded:
        return forwarded.split(",")[-1].strip()
    return peer


@router.post("/novac")
async def novac_webhook(
    request: Request,
    session: SessionDep,
    settings: SettingsDep,
) -> dict[str, bool]:
    source = _source_ip(request, settings.forwarded_allow_ips)
    if source not in settings.novac_webhook_allowed_ips:
        raise PermissionDeniedError("Webhook source is not allowed")

    try:
        body = await request.json()
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="Invalid JSON webhook payload") from exc
    if not isinstance(body, dict):
        raise PermissionDeniedError("Invalid webhook payload")
    data = body.get("data")
    if not isinstance(data, dict):
        raise PermissionDeniedError("Invalid webhook payload")

    notify_type = str(body.get("notifyType") or data.get("status") or "unknown")
    reference = str(data.get("transactionReference") or data.get("reference") or "")
    payload_hash = hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":"), default=str).encode()
    ).hexdigest()

    order = await session.scalar(
        select(PaymentOrder).where(PaymentOrder.provider_reference == reference)
    ) if reference else None
    event = PaymentEvent(
        order_id=order.id if order else None,
        provider_name="novac",
        provider_reference=reference or None,
        event_type="collection",
        notify_type=notify_type,
        status=notify_type,
        payload_hash=payload_hash,
        created_at=datetime.now(UTC),
    )
    session.add(event)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        return {"received": True}

    if order:
        # Re-verify server-side with Novac before trusting status.
        await service.verify_order(session, settings, order.user_id, order.id)
        await reconciliation.enqueue(
            session,
            job_type="PAYMENT_VERIFY",
            deduplication_key=f"payment-verify:{order.id}:{notify_type}:{payload_hash[:16]}",
            payload={"order_id": str(order.id), "user_id": str(order.user_id)},
        )
    else:
        logger.info(
            "novac webhook for unknown provider reference",
            extra={"provider_reference": reference},
        )
    return {"received": True}
