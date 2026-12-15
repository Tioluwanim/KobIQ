"""Safely probe Firebase Admin credential initialization and token failure behavior."""

from dotenv import dotenv_values

from app.core.config import get_settings
from app.modules.auth.firebase import verify_id_token


def main() -> int:
    env = dotenv_values(".env")
    settings = get_settings()
    project_id = env.get("FIREBASE_PROJECT_ID") or settings.firebase_project_id
    credentials_file = env.get("FIREBASE_CREDENTIALS_PATH") or settings.firebase_credentials_file
    if not project_id:
        print("Firebase project: NOT CONFIGURED")
        return 2
    if not credentials_file:
        print("Firebase credentials: NOT CONFIGURED")
        return 2

    print("Firebase project: CONFIGURED")
    print("Firebase credentials: CONFIGURED")
    try:
        verify_id_token("definitely-invalid-test-token", project_id, credentials_file)
    except Exception as exc:
        print(f"Invalid token rejection: OK ({type(exc).__name__})")
        return 0
    print("Invalid token rejection: FAILED")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
