from app.main import create_app
from tests.conftest import make_settings


def test_intelligence_and_opportunity_routes_are_exposed_with_schemas() -> None:
    schema = create_app(make_settings()).openapi()
    paths = schema["paths"]

    assert "/api/v1/intelligence/twin" in paths
    assert "/api/v1/intelligence/twin/history" in paths
    assert "/api/v1/intelligence/twin/refresh" in paths
    assert "/api/v1/intelligence/twin/forecast" in paths
    assert "/api/v1/intelligence/guardian/assess" in paths
    assert "/api/v1/intelligence/guardian/events/{event_id}/assess" in paths
    assert "/api/v1/intelligence/simulation/run" in paths
    assert "/api/v1/intelligence/simulations/{simulation_id}" in paths
    assert "/api/v1/opportunities/recommendations" in paths
