from dataclasses import dataclass, field
from pathlib import Path
import os

from dotenv import load_dotenv


_BACKEND_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(_BACKEND_ROOT / ".env", override=False)


def _default_database_path() -> Path:
    configured = os.getenv("PATROL_DB_PATH")
    if configured:
        return Path(configured).expanduser()
    return Path(__file__).resolve().parents[1] / "data" / "patrol.db"


@dataclass(frozen=True)
class Settings:
    app_name: str = "Patrol-Sim V2 API"
    app_version: str = "2.0.0-phase3"
    allowed_origins: tuple[str, ...] = ("*",)
    database_path: Path = field(default_factory=_default_database_path)
    static_dir: Path | None = None
    deepseek_api_key: str | None = None
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-flash"
    llm_timeout_seconds: float = 12.0
    llm_max_retries: int = 1

    @classmethod
    def from_env(cls) -> "Settings":
        origins = tuple(
            origin.strip()
            for origin in os.getenv("PATROL_ALLOWED_ORIGINS", "*").split(",")
            if origin.strip()
        )
        return cls(
            allowed_origins=origins or ("*",),
            database_path=_default_database_path(),
            static_dir=(
                Path(os.environ["PATROL_STATIC_DIR"]).expanduser()
                if os.getenv("PATROL_STATIC_DIR")
                else None
            ),
            deepseek_api_key=os.getenv("DEEPSEEK_API_KEY") or None,
            deepseek_base_url=os.getenv(
                "DEEPSEEK_BASE_URL", "https://api.deepseek.com"
            ).rstrip("/"),
            deepseek_model=os.getenv("DEEPSEEK_MODEL", "deepseek-flash"),
            llm_timeout_seconds=float(os.getenv("LLM_TIMEOUT_SECONDS", "12")),
            llm_max_retries=int(os.getenv("LLM_MAX_RETRIES", "1")),
        )
