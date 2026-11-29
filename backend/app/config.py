from dataclasses import dataclass, field
from pathlib import Path
import os


def _default_database_path() -> Path:
    configured = os.getenv("PATROL_DB_PATH")
    if configured:
        return Path(configured).expanduser()
    return Path(__file__).resolve().parents[1] / "data" / "patrol.db"


@dataclass(frozen=True)
class Settings:
    app_name: str = "Patrol-Sim V2 API"
    app_version: str = "2.0.0-phase0"
    allowed_origins: tuple[str, ...] = ("*",)
    database_path: Path = field(default_factory=_default_database_path)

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
        )
