"""Own profile. There is no user ID in these paths, so there is nothing to tamper with."""

from fastapi import APIRouter

from app.api.dependencies import SessionDep
from app.modules.auth.dependencies import PrincipalDep
from app.modules.users import service
from app.modules.users.schemas import ProfileUpdate, UserProfile

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me")
async def read_me(principal: PrincipalDep) -> UserProfile:
    return UserProfile.of(principal.user)


@router.patch("/me")
async def update_me(
    data: ProfileUpdate, principal: PrincipalDep, session: SessionDep
) -> UserProfile:
    return UserProfile.of(await service.update_profile(session, principal.user, data))
