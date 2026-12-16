"""Optional real browser -> in-process FastAPI -> isolated PostgreSQL test."""

import asyncio
import os
from datetime import date, timedelta
from uuid import uuid4

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.api.dependencies import get_session
from app.api.v1.router import api_v1_router
from app.modules.auth.dependencies import Principal, get_principal
from app.modules.users.models import User
from tests.conftest import TEST_DATABASE_URL, make_settings


@pytest.mark.skipif(
    not (os.getenv("TEST_DATABASE_URL") and os.getenv("MONEY_BROWSER")),
    reason="requires a local frontend and test database",
)
async def test_savings_journey() -> None:
    playwright = pytest.importorskip("playwright.async_api")
    engine = create_async_engine(TEST_DATABASE_URL)
    async with engine.connect() as conn:
        await conn.begin()
        async with AsyncSession(
            bind=conn, expire_on_commit=False, join_transaction_mode="create_savepoint"
        ) as db:
            student = User(
                email=f"{uuid4()}@example.org",
                password_hash="unused",
                first_name="Ada",
                last_name="Test",
                phone_number="+2348000000000",
            )
            db.add(student)
            await db.commit()
            app = FastAPI()
            app.include_router(api_v1_router)
            app.state.settings = make_settings()
            app.dependency_overrides[get_session] = lambda: db
            app.dependency_overrides[get_principal] = lambda: Principal(
                user=student, session_id=uuid4()
            )
            lock = asyncio.Lock()
            errors = []
            async with (
                AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
                playwright.async_playwright() as pw,
            ):

                async def forward(route):
                    request = route.request
                    path = "/api/v1/" + request.url.split("/api/v1/")[1]
                    async with lock:
                        response = await client.request(
                            request.method,
                            path,
                            content=request.post_data_buffer,
                            headers={
                                k: v
                                for k, v in request.headers.items()
                                if k in ["content-type", "idempotency-key"]
                            },
                        )
                    if response.is_error:
                        errors.append((path, response.status_code))
                    await route.fulfill(
                        status=response.status_code,
                        body=response.content,
                        content_type="application/json",
                        headers={"Access-Control-Allow-Origin": "*"},
                    )

                browser = await pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
                for width in [375, 1280]:
                    page = await browser.new_page(viewport={"width": width, "height": 830})
                    page.set_default_timeout(5000)
                    await page.route("**/api/v1/**", forward)
                    await page.add_init_script("""sessionStorage.setItem('kobiq_access','ui-test');
                    localStorage.setItem('kobiq_consent',JSON.stringify({
                    version:1,decidedAt:new Date().toISOString(),functional:false}))""")
                    base = "http://127.0.0.1:3210/app"
                    await page.goto(base + "/plans")
                    goal = f"Books {width}"
                    await page.locator("input[name=name]").fill(goal)
                    await page.locator("input[name=target_amount]").fill("15000")
                    await page.locator("input[name=target_date]").fill(
                        (date.today() + timedelta(days=30)).isoformat()
                    )
                    await page.get_by_text("Create goal", exact=True).click()
                    card = page.locator("article").filter(has_text=goal)
                    await card.locator("input[name=amount]").fill("2000")
                    await card.get_by_text("Record saving").click()
                    await page.get_by_text("Saving recorded", exact=True).first.wait_for()
                    await page.goto(base + "/activity")
                    await page.get_by_text("Savings contribution", exact=True).first.wait_for()
                    assert await page.evaluate("document.documentElement.scrollWidth") <= width
                    await page.get_by_text("See your Financial Twin", exact=False).click()
                    await page.get_by_role("heading", name="Your financial twin").wait_for()
                    await page.wait_for_load_state("networkidle")
                    await page.close()
                await browser.close()
                assert not errors
        await conn.rollback()
    await engine.dispose()
