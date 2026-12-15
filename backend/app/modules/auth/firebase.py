"""Firebase Admin token verification and account identity mapping."""

from typing import Any, cast

_initialized = False


def verify_id_token(
    token: str, project_id: str | None, credentials_file: str | None
) -> dict[str, Any]:
    """Verify a Firebase ID token. Never accept browser-supplied identity fields."""
    global _initialized
    if not project_id:
        raise RuntimeError("Firebase authentication is not configured")

    try:
        from firebase_admin import auth, credentials, initialize_app  # type: ignore[import-untyped]
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "Firebase authentication dependency is not installed on this backend"
        ) from exc

    if not _initialized:
        credential = credentials.Certificate(credentials_file) if credentials_file else None
        options = {"projectId": project_id}
        initialize_app(credential, options)
        _initialized = True
    claims = auth.verify_id_token(token, check_revoked=True)
    if claims.get("email_verified") is not True:
        raise auth.InvalidIdTokenError("A verified email is required")
    if claims.get("iss") != f"https://securetoken.google.com/{project_id}":
        raise auth.InvalidIdTokenError("Invalid Firebase issuer")
    if claims.get("aud") != project_id:
        raise auth.InvalidIdTokenError("Invalid Firebase audience")
    return cast(dict[str, Any], claims)
