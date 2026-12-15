"""Promote an existing, email-verified user to admin. This is how the first admin is made.

uv run python -m scripts.create_admin you@example.com
"""

import argparse
import asyncio

from sqlalchemy import select

from app.core.config import get_settings
from app.infrastructure.database.session import create_engine, create_session_factory
from app.modules.audit import service as audit
from app.modules.auth.service import revoke_sessions
from app.modules.users.models import User
from app.modules.users.permissions import Role


async def promote(email: str) -> None:
    engine = create_engine(get_settings())
    try:
        async with create_session_factory(engine)() as session:
            user = await session.scalar(select(User).where(User.email == email.strip().lower()))
            if user is None:
                raise SystemExit("No such user. Register through the API first.")
            if user.email_verified_at is None:
                raise SystemExit("That user has not verified their email.")
            previous, user.role = user.role, Role.ADMIN.value
            await revoke_sessions(session, user.id, "role_changed")
            audit.record(
                session,
                actor_id=None,
                action="user.role_changed",
                target_type="user",
                target_id=user.id,
                details={"from": previous, "to": Role.ADMIN.value, "via": "create_admin script"},
            )
            await session.commit()
            print(f"{user.email} is now an admin. They need to log in again.")
    finally:
        await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("email")
    asyncio.run(promote(parser.parse_args().email))


if __name__ == "__main__":
    main()
