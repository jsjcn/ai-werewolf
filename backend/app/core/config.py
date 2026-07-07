from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]


def _load_dotenv(path: Path = PROJECT_ROOT / ".env") -> None:
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip().lstrip("\ufeff"), value.strip().strip('"').strip("'"))


_load_dotenv()


def _bool_env(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    app_name: str = "AI Werewolf Agent Team"
    database_url: str = os.getenv("DATABASE_URL", f"sqlite:///{PROJECT_ROOT / 'werewolf.db'}")
    deepseek_api_key: str | None = os.getenv("XIAOMI_API_KEY") or os.getenv("DEEPSEEK_API_KEY")
    deepseek_base_url: str = (
        os.getenv("XIAOMI_BASE_URL")
        or os.getenv("DEEPSEEK_BASE_URL")
        or "https://token-plan-cn.xiaomimimo.com/v1"
    )
    deepseek_model: str = os.getenv("XIAOMI_MODEL") or os.getenv("DEEPSEEK_MODEL") or "mimo-v2.5-pro"
    use_llm: bool = _bool_env("AGENT_USE_LLM", False)
    dev_self_edit_code: bool = _bool_env("DEV_SELF_EDIT_CODE", False)


def get_settings() -> Settings:
    return Settings()
