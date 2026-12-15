"""Payment use cases, state transitions and reconciliation."""

import hashlib
import json
from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import AppError, ConflictError, NotFoundError, ServiceUnavailableError
from app.modules.payments.domain import PaymentStatus, can_transition
from app.modules.payments.models import PaymentEvent, PaymentOrder
from app.modules.payments.providers.novac import NovacAdapter, NovacError


def request_hash(payload: dict[str, object]) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(encoded.encode()).hexdigest()


def _now() -> datetime:
    return datetime.now(UTC)


async def verify_order_owner(session: AsyncSession, user_id: UUID, order_id: UUID) -> PaymentOrder:
    order = await session.scalar(
        select(PaymentOrder).where(
            PaymentOrder.id == order_id,
            PaymentOrder.user_id == user_id,
        )
    )
    if order is None:
        raise NotFoundError("Payment order not found")
    return order


async def get_by_provider_reference(
    session: AsyncSession, user_id: UUID, provider_reference: str
) -> PaymentOrder:
    order = await session.scalar(
        select(PaymentOrder).where(
            PaymentOrder.provider_reference == provider_reference,
            PaymentOrder.user_id == user_id,
        )
    )
    if order is None:
        raise NotFoundError("Payment order not found")
    return order


def adapter_for(settings: Settings) -> NovacAdapter:
    if not settings.novac_public_key or not settings.novac_secret_key:
        raise ServiceUnavailableError("Novac is not configured")
    return NovacAdapter(
        public_key=settings.novac_public_key.get_secret_value(),
        secret_key=settings.novac_secret_key.get_secret_value(),
        base_url=settings.novac_base_url,
        timeout=settings.novac_timeout_seconds,
    )


async def create_order(
    session: AsyncSession,
    *,
    user_id: UUID,
    order_type: str,
    amount: Decimal,
    idempotency_key: str,
    description: str,
    metadata: dict[str, object],
) -> PaymentOrder:
    """Create an order only from a server-calculated trusted amount."""
    if amount <= 0:
        raise AppError("Payment amount must be greater than zero")
    fingerprint = request_hash(
        {
            "order_type": order_type,
            "amount": str(amount),
            "description": description,
            "metadata": metadata,
        }
    )

    found = await session.scalar(
        select(PaymentOrder)
        .where(
            PaymentOrder.user_id == user_id,
            PaymentOrder.idempotency_key == idempotency_key,
        )
        .with_for_update()
    )
    if found:
        if found.metadata_json.get("request_hash") != fingerprint:
            raise ConflictError("The Idempotency-Key was reused for a different payment request")
        return found

    order = PaymentOrder(
        user_id=user_id,
        order_type=order_type,
        amount=amount,
        currency="NGN",
        customer_reference=f"KBQ-{uuid4().hex.upper()}",
        provider_reference=None,
        provider_name="novac",
        description=description,
        metadata_json={**metadata, "request_hash": fingerprint},
        status=PaymentStatus.CREATED,
        expires_at=_now() + timedelta(hours=1),
        idempotency_key=idempotency_key,
    )
    session.add(order)
    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        found = await session.scalar(
            select(PaymentOrder).where(
                PaymentOrder.user_id == user_id,
                PaymentOrder.idempotency_key == idempotency_key,
            )
        )
        if found:
            if found.metadata_json.get("request_hash") != fingerprint:
                raise ConflictError(
                    "The Idempotency-Key was reused for a different payment request"
                ) from exc
            return found
        raise ConflictError("Payment order could not be created") from exc
    await session.refresh(order)
    return order


async def initiate_checkout(
    session: AsyncSession,
    settings: Settings,
    order: PaymentOrder,
    email: str,
    first_name: str,
    last_name: str,
    phone_number: str,
) -> dict[str, object]:
    found_order = await session.get(PaymentOrder, order.id)
    if found_order is None:
        raise NotFoundError("Payment order not found")
    order = found_order
    await session.refresh(order, with_for_update=True)
    if not can_transition(order.status, PaymentStatus.PENDING):
        raise ConflictError(f"This payment cannot be initiated from {order.status}")

    provider_reference = order.provider_reference or f"KBQ{uuid4().hex[:32].upper()}"
    if len(provider_reference) < 16:
        provider_reference = f"KBQ{provider_reference}"
    adapter = adapter_for(settings)
    try:
        data = await adapter.initiate(
            transaction_reference=provider_reference,
            amount=order.amount,
            redirect_url=(
                f"{settings.frontend_base_url.rstrip('/')}/app/payments/complete"
                f"?order_id={order.id}"
            ),
            email=email,
            first_name=first_name,
            last_name=last_name,
            phone_number=phone_number,
            description=order.description,
        )
    except (NovacError, TimeoutError) as exc:
        raise ServiceUnavailableError("Novac checkout could not be created") from exc

    returned_reference = str(data.get("transactionReference") or "")
    redirect_url = str(data.get("paymentRedirectUrl") or "")
    if returned_reference != provider_reference or not redirect_url:
        raise AppError("Novac returned an unexpected checkout response")
    order.provider_reference = provider_reference
    if not can_transition(PaymentStatus(order.status), PaymentStatus.PENDING):
        raise ConflictError("This payment state changed while checkout was being created")
    order.status = PaymentStatus.PENDING
    await session.commit()
    await session.refresh(order)
    return {
        "order_id": str(order.id),
        "transaction_reference": provider_reference,
        "redirect_url": redirect_url,
        "status": order.status,
    }


async def verify_order(
    session: AsyncSession,
    settings: Settings,
    user_id: UUID,
    order_id: UUID,
) -> PaymentOrder:
    order = await session.scalar(
        select(PaymentOrder)
        .where(PaymentOrder.id == order_id, PaymentOrder.user_id == user_id)
        .with_for_update()
    )
    if order is None:
        raise NotFoundError("Payment order not found")
    if not order.provider_reference:
        raise ConflictError("Checkout has not been initiated")

    adapter = adapter_for(settings)
    try:
        data = await adapter.verify(order.provider_reference)
    except (NovacError, TimeoutError):
        order.status = PaymentStatus.UNKNOWN
        order.failure_reason = "Provider verification unavailable"
        await session.commit()
        return order

    reference = str(data.get("transactionReference") or data.get("reference") or "")
    amount = data.get("amount")
    currency = str(data.get("currency") or "")
    domain = str(data.get("domain") or "").lower()
    gateway_code = str(data.get("gatewayResponseCode") or "")
    status = str(data.get("status") or "").lower()

    try:
        parsed_amount = Decimal(str(amount)) if amount is not None else None
    except (InvalidOperation, ValueError):
        parsed_amount = None

    mismatch = (
        reference != order.provider_reference
        or currency.upper() != "NGN"
        or domain not in {"", settings.novac_environment}
        or parsed_amount is None
        or parsed_amount != order.amount
    )
    new_status: PaymentStatus
    if mismatch:
        new_status = PaymentStatus.UNKNOWN
        order.failure_reason = "Provider verification mismatch"
    elif status in {"successful", "success"} and gateway_code in {"", "00"}:
        new_status = PaymentStatus.SUCCEEDED
        order.completed_at = _now()
        order.failure_reason = None
    elif status in {"pending", "verification_pending"}:
        new_status = PaymentStatus.PENDING
    elif status in {"reversed"}:
        new_status = PaymentStatus.REVERSED
    elif status in {"failed", "cancelled", "abandoned"}:
        new_status = PaymentStatus.FAILED
    else:
        new_status = PaymentStatus.UNKNOWN

    current_status = PaymentStatus(order.status)
    if can_transition(current_status, new_status):
        order.status = new_status
    elif current_status != new_status:
        order.status = PaymentStatus.UNKNOWN

    event_hash = request_hash(data)
    existing_event = await session.scalar(
        select(PaymentEvent.id).where(
            PaymentEvent.provider_name == "novac",
            PaymentEvent.provider_reference == order.provider_reference,
            PaymentEvent.event_type == "verification",
            PaymentEvent.notify_type == status,
        )
    )
    if existing_event is None:
        session.add(
            PaymentEvent(
                order_id=order.id,
                provider_name="novac",
                provider_reference=order.provider_reference,
                event_type="verification",
                notify_type=status,
                status=order.status,
                payload_hash=event_hash,
                created_at=_now(),
            )
        )

    await session.commit()
    await session.refresh(order)
    return order
