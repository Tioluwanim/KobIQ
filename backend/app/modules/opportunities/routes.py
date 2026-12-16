"""Student endpoints. Everything needs a signed-in (email-verified) account."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query
from sqlalchemy import select

from app.api.dependencies import SessionDep
from app.modules.auth.dependencies import PrincipalDep
from app.modules.financial_profiles.service import lagos_today
from app.modules.intelligence.agents.opportunities.matching import rank_opportunities
from app.modules.opportunities import service
from app.modules.opportunities.domain import Category
from app.modules.opportunities.schemas import (
    OpportunityCreate,
    OpportunityUpdate,
    OwnOpportunity,
    PublicOpportunity,
    Received,
    ReportCreate,
)
from app.modules.savings.models import SavingsPlan
from app.shared.pagination import Limit, Offset, Page

router = APIRouter(prefix="/opportunities", tags=["opportunities"])


@router.get("/recommendations")
async def recommendations(
    principal: PrincipalDep,
    session: SessionDep,
    limit: Limit = 20,
    offset: Offset = 0,
) -> dict[str, object]:
    """Rank published, current listings; eligibility remains NEEDS_REVIEW."""
    rows, total = await service.search(
        session,
        query=None,
        category=None,
        include_closed=False,
        free_only=False,
        limit=100,
        offset=0,
    )
    profile = principal.user
    goals = await session.scalars(
        select(SavingsPlan.name)
        .where(SavingsPlan.user_id == profile.id, SavingsPlan.status == "ACTIVE")
        .order_by(SavingsPlan.target_date, SavingsPlan.id)
        .limit(5)
    )
    aim = " ".join(filter(None, [profile.financial_aim, *goals]))
    ranked = rank_opportunities(
        [service.public_view(row) for row in rows],
        institution=profile.institution,
        study_level=profile.study_level,
        financial_aim=aim or None,
        today=lagos_today(),
    )
    return {
        "items": ranked[offset : offset + limit],
        "total": len(ranked),
        "catalogue_total": total,
        "candidate_window": "100 most recently published visible listings",
        "limit": limit,
        "offset": offset,
        "matching_profile": {
            "available_fields": [
                name
                for name, value in {
                    "institution": profile.institution,
                    "study_level": profile.study_level,
                    "financial_aim": profile.financial_aim,
                }.items()
                if value
            ],
            "missing_fields": [
                name
                for name, value in {
                    "institution": profile.institution,
                    "study_level": profile.study_level,
                    "financial_aim": profile.financial_aim,
                }.items()
                if not value
            ],
        },
    }


@router.get("")
async def search(
    _: PrincipalDep,
    session: SessionDep,
    q: Annotated[str | None, Query(max_length=100)] = None,
    category: Category | None = None,
    include_closed: bool = False,
    free_only: bool = False,
    limit: Limit = 20,
    offset: Offset = 0,
) -> Page[PublicOpportunity]:
    rows, total = await service.search(
        session,
        query=q,
        category=category,
        include_closed=include_closed,
        free_only=free_only,
        limit=limit,
        offset=offset,
    )
    items = [service.public_view(r) for r in rows]
    return Page(items=items, total=total, limit=limit, offset=offset)


@router.post("", status_code=201)
async def submit(
    data: OpportunityCreate, principal: PrincipalDep, session: SessionDep
) -> OwnOpportunity:
    return service.own_view(await service.submit(session, principal.user.id, data))


@router.get("/mine")
async def mine(
    principal: PrincipalDep, session: SessionDep, limit: Limit = 20, offset: Offset = 0
) -> Page[OwnOpportunity]:
    rows, total = await service.list_own(session, principal.user.id, limit=limit, offset=offset)
    items = [service.own_view(r) for r in rows]
    return Page(items=items, total=total, limit=limit, offset=offset)


@router.get("/mine/{opportunity_id}")
async def mine_one(
    opportunity_id: UUID, principal: PrincipalDep, session: SessionDep
) -> OwnOpportunity:
    return service.own_view(await service.get_own(session, principal.user.id, opportunity_id))


@router.get("/{opportunity_id}")
async def read(opportunity_id: UUID, _: PrincipalDep, session: SessionDep) -> PublicOpportunity:
    return service.public_view(await service.get_published(session, opportunity_id))


@router.patch("/{opportunity_id}")
async def edit(
    opportunity_id: UUID,
    data: OpportunityUpdate,
    principal: PrincipalDep,
    session: SessionDep,
) -> OwnOpportunity:
    row = await service.edit(session, principal.user.id, opportunity_id, data)
    return service.own_view(row)


@router.post("/{opportunity_id}/withdraw")
async def withdraw(
    opportunity_id: UUID, principal: PrincipalDep, session: SessionDep
) -> OwnOpportunity:
    row = await service.withdraw(session, principal.user.id, opportunity_id)
    return service.own_view(row)


@router.post("/{opportunity_id}/report", status_code=202)
async def report(
    opportunity_id: UUID, data: ReportCreate, principal: PrincipalDep, session: SessionDep
) -> Received:
    await service.report(session, principal.user.id, opportunity_id, data)
    return Received()
