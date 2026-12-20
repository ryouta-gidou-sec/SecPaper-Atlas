"""Application settings, directory creation, and safe logging configuration."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Settings:
    """Runtime settings loaded from environment variables."""

    project_root: Path = field(repr=False)
    inbox_dir: Path = field(repr=False)
    data_dir: Path = field(repr=False)
    logs_dir: Path = field(repr=False)
    database_path: Path = field(repr=False)
    openai_api_key: str | None = field(repr=False)
    openai_model: str = field(repr=False)
    classifier_provider: str = "local"
    local_llm_model: str = field(default="", repr=False)
    local_llm_base_url: str = field(default="http://127.0.0.1:11434", repr=False)
    local_llm_timeout: float = 180
    local_llm_validation_retries: int = 1
    custom_openai_endpoint: bool = False

    @property
    def classifier_model(self) -> str:
        return self.local_llm_model if self.classifier_provider == "local" else self.openai_model

    def ensure_directories(self) -> None:
        """Create application-owned directories without touching source PDFs."""

        for directory in (self.inbox_dir, self.data_dir, self.logs_dir):
            directory.mkdir(parents=True, exist_ok=True)


class SettingsError(ValueError):
    """Only fixed messages are safe to display before the UI starts."""


def get_settings(project_root: Path | None = None) -> Settings:
    """Load settings, allowing tests to provide an isolated project root."""

    root = (project_root or PROJECT_ROOT).resolve()
    load_dotenv(root / ".env", override=False)
    data_dir = root / "data"
    inbox = root / "papers" / "inbox"
    database_path = Path(os.getenv("DATABASE_PATH", str(data_dir / "papers.db"))).resolve()
    if database_path.is_relative_to(inbox.resolve()):
        raise SettingsError("DATABASE_PATH must be outside papers/inbox.")
    try:
        timeout = float(os.getenv("LOCAL_LLM_TIMEOUT", "180"))
        retries = int(os.getenv("LOCAL_LLM_VALIDATION_RETRIES", "1"))
    except ValueError:
        raise SettingsError("Check LOCAL_LLM_TIMEOUT and LOCAL_LLM_VALIDATION_RETRIES.") from None
    api_key = os.getenv("OPENAI_API_KEY") or None
    local_model = os.getenv("LOCAL_LLM_MODEL", "").strip()
    openai_model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    provider = os.getenv("CLASSIFIER_PROVIDER", "local").strip().lower()
    if provider == "local":
        active_model = local_model
    elif provider == "openai":
        active_model = openai_model
    else:
        active_model = ""
    # A short placeholder can coincidentally occur inside a normal model name.
    # Reject a pasted key, while ignoring the model for an inactive provider.
    if api_key and (active_model == api_key or (len(api_key) >= 8 and api_key in active_model)):
        raise SettingsError("Check the configured model names.")
    # Do not expose credentials accidentally supplied as a model identifier.
    if re.search(r"(?i)://[^/\s]*@", active_model) or re.search(
        r"(?i)[?&](?:api_?key|token|password|secret)=", active_model
    ):
        raise SettingsError("Check the configured model names.")
    return Settings(
        project_root=root,
        inbox_dir=inbox,
        data_dir=data_dir,
        logs_dir=root / "logs",
        database_path=database_path,
        openai_api_key=api_key,
        custom_openai_endpoint=bool(os.getenv("OPENAI_BASE_URL")),
        openai_model=openai_model,
        classifier_provider=provider,
        local_llm_model=local_model,
        local_llm_base_url=os.getenv("LOCAL_LLM_BASE_URL", "http://127.0.0.1:11434"),
        local_llm_timeout=timeout,
        local_llm_validation_retries=retries,
    )


def configure_logging(logs_dir: Path) -> logging.Logger:
    """Configure a rotating file logger that never records paper text or secrets."""

    logs_dir.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("research_paper_classifier")
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        handler = RotatingFileHandler(
            logs_dir / "app.log",
            maxBytes=1_000_000,
            backupCount=3,
            encoding="utf-8",
        )
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
        )
        logger.addHandler(handler)
    return logger
