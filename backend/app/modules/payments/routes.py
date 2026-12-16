"""Stable KobIQ-owned payment API routes."""

from typing import Any
from uuid import UUID

from fastapi import APIRouter
from sqlalchemy import select

from app.api.dependencies import SessionDep, SettingsDep
from app.core.exceptions import AppError
from app.modules.auth.dependencies import PrincipalDep
from app.modules.payments import receiving, service
from app.modules.payments.models import PaymentOrder, ReceivingAccount
from app.modules.payments.schemas import (
    CheckoutView,
    CreatePaymentRequest,
    PaymentView,
    VirtualAccountRequest,
)
from app.shared.idempotency import IdempotencyKey
from app.shared.pagination import Limit, Offset, Page

router = APIRouter(prefix="/payments", tags=["payments"])


def view(order: PaymentOrder) -> PaymentView:
    return PaymentView(
        id=order.id,
        order_type=order.order_type,
        amount=str(order.amount),
        currency=order.currency,
        customer_reference=order.customer_reference,
        provider_reference=order.provider_reference,
        status=order.status,
        description=order.description,
        created_at=order.created_at,
        updated_at=order.updated_at,
        expires_at=order.expires_at,
        completed_at=order.completed_at,
    )


@router.post("", status_code=201)
async def create(
    data: CreatePaymentRequest,
    key: IdempotencyKey,
    principal: PrincipalDep,
    session: SessionDep,
) -> PaymentView:
    order = await service.create_order(
        session,
        user_id=principal.user.id,
        order_type=data.order_type,
        amount=data.amount,
        idempotency_key=key,
        description=data.description,
        metadata={},
    )
    return view(order)


@router.get("/capabilities")
async def capabilities(principal: PrincipalDep, settings: SettingsDep) -> dict[str, Any]:
    # Configuration only. Never equate configured credentials with provider availability.
    return {
        "checkout_configured": bool(settings.novac_public_key and settings.novac_secret_key),
        "environment": settings.novac_environment,
        "receiving_enabled": receiving.enabled(settings),
    }


@router.get("/receiving/account")
async def receiving_account(
    principal: PrincipalDep, settings: SettingsDep, session: SessionDep
) -> dict[str, Any]:
    if not receiving.enabled(settings):
        return {"enabled": False, "account": None}
    row = await session.get(ReceivingAccount, principal.user.id)
    return {"enabled": True, "account": receiving.view(row) if row else None}


@router.get("/receiving/banks")
async def receiving_banks(principal: PrincipalDep, settings: SettingsDep) -> dict[str, Any]:
    return {"items": await receiving.banks(settings)}


@router.post("/receiving/accounts", status_code=201)
async def create_receiving_account(
    data: VirtualAccountRequest, principal: PrincipalDep, settings: SettingsDep, session: SessionDep
) -> dict[str, Any]:
    if (
        data.account_type != "reserved"
        or data.amount is not None
        or data.expiry_in_minutes is not None
    ):
        raise AppError("Only reserved receiving accounts are supported")
    return await receiving.reserve(session, settings, principal.user, data.bank_code)


@router.get("")
async def list_orders(
    principal: PrincipalDep,
    session: SessionDep,
    limit: Limit = 50,
    offset: Offset = 0,
) -> Page[PaymentView]:
    from sqlalchemy import func

    total = await session.scalar(
        select(func.count())
        .select_from(PaymentOrder)
        .where(PaymentOrder.user_id == principal.user.id)
    )
    rows = await session.scalars(
        select(PaymentOrder)
        .where(PaymentOrder.user_id == principal.user.id)
        .order_by(PaymentOrder.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return Page(
        items=[view(order) for order in rows],
        total=total or 0,
        limit=limit,
        offset=offset,
    )


@router.post("/{order_id}/initiate", status_code=200)
async def initiate(
    order_id: UUID,
    principal: PrincipalDep,
    session: SessionDep,
    settings: SettingsDep,
) -> CheckoutView:
    order = await service.verify_order_owner(session, principal.user.id, order_id)
    result = await service.initiate_checkout(
        session,
        settings,
        order,
        principal.user.email,
        principal.user.first_name,
        principal.user.last_name,
        principal.user.phone_number,
    )
    return CheckoutView(**result)


@router.post("/{order_id}/verify")
async def verify(
    order_id: UUID,
    principal: PrincipalDep,
    session: SessionDep,
    settings: SettingsDep,
) -> PaymentView:
    order = await service.verify_order(session, settings, principal.user.id, order_id)
    return view(order)


@router.get("/by-reference/{provider_reference}")
async def read_order_by_reference(
    provider_reference: str,
    principal: PrincipalDep,
    session: SessionDep,
) -> PaymentView:
    order = await service.get_by_provider_reference(session, principal.user.id, provider_reference)
    return view(order)


@router.get("/{order_id}")
async def read_order(
    order_id: UUID,
    principal: PrincipalDep,
    session: SessionDep,
) -> PaymentView:
    order = await service.verify_order_owner(session, principal.user.id, order_id)
    return view(order)
