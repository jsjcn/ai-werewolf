from __future__ import annotations

SENSITIVE_ENV_NAMES = {"DEEPSEEK_API_KEY", "OPENAI_API_KEY", "API_KEY"}


def redact_secret(value: str | None) -> str:
    if not value:
        return ""
    if len(value) <= 8:
        return "***"
    return f"{value[:3]}***{value[-4:]}"


def assert_no_secret_in_text(text: str, known_secrets: list[str] | None = None) -> bool:
    for secret in known_secrets or []:
        if secret and secret in text:
            return False
    return True

