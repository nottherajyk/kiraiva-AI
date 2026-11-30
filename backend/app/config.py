import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo


@dataclass(frozen=True)
class Settings:
    database_path: Path
    timezone: ZoneInfo
    llm_provider: str = "auto"
    gemini_api_key: str = ""
    openai_api_key: str = ""

    def now(self) -> datetime:
        return datetime.now(self.timezone)

    def providers(self) -> list[tuple[str, str]]:
        available = [("gemini", self.gemini_api_key), ("openai", self.openai_api_key)]
        return [(name, key) for name, key in available if key and self.llm_provider in ("auto", name)]


def load_settings() -> Settings:
    default_db = Path(__file__).resolve().parents[2] / "data" / "kiraiva.db"
    url = os.getenv("DATABASE_URL", f"sqlite:///{default_db.as_posix()}")
    if not url.startswith("sqlite:///") or not url.removeprefix("sqlite:///"):
        raise ValueError("DATABASE_URL must point to a SQLite file")
    provider = os.getenv("LLM_PROVIDER", "auto").strip().lower()
    if provider not in {"auto", "local", "gemini", "openai"}:
        raise ValueError("LLM_PROVIDER must be auto, local, gemini, or openai")
    return Settings(
        database_path=Path(url.removeprefix("sqlite:///")),
        timezone=ZoneInfo(os.getenv("TZ", "Asia/Kolkata")),
        llm_provider=provider,
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
    )
