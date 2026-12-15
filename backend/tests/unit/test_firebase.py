import pytest

from app.modules.auth.firebase import verify_id_token


def test_firebase_requires_project_configuration() -> None:
    with pytest.raises(RuntimeError, match="not configured"):
        verify_id_token("token", None, None)
