import json
import logging

from app.core.logging import REDACTED, JsonFormatter, redact, redact_text


def test_sensitive_keys_are_redacted_at_any_depth() -> None:
    cleaned = redact(
        {"user": {"password": "a", "refresh_token": "b"}, "items": [{"apiKey": "c"}], "n": 1}
    )
    assert cleaned == {
        "user": {"password": REDACTED, "refresh_token": REDACTED},
        "items": [{"apiKey": REDACTED}],
        "n": 1,
    }


def test_secrets_inside_free_text_are_redacted() -> None:
    text = (
        "Authorization: Bearer abc.def.ghi password=hunter2 "
        "postgresql://kobiq:s3cret@db/x card 4111111111111111"
    )
    cleaned = redact_text(text)
    for secret in ("abc.def.ghi", "hunter2", "s3cret", "4111111111111111"):
        assert secret not in cleaned


def test_novac_keys_are_redacted_anywhere() -> None:
    for key in ("nc_testpk_abc123", "nc_livesk_abc123"):
        assert key not in redact_text(f"rejected {key} by provider")


def test_formatter_redacts_message_extras_and_tracebacks() -> None:
    try:
        raise RuntimeError("token=leak-in-traceback")
    except RuntimeError:
        import sys

        record = logging.getLogger("t").makeRecord(
            "t",
            logging.ERROR,
            __file__,
            1,
            "secret=%s",
            ("leak-in-args",),
            sys.exc_info(),
            extra={"authorization": "leak-in-extra"},
        )
    output = JsonFormatter().format(record)
    json.loads(output)
    assert "leak-in" not in output
