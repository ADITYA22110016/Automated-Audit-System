from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_DIR / ".env", extra="ignore")

    nvidia_api_key: str = ""
    nemotron_model: str = "nvidia/nemotron-3.5-lightning-30b-a3b"
    # Nemotron 3.5 "thinks" before answering by default. The reasoning tokens count
    # against max_tokens, so with tight limits the visible answer can come back empty.
    # Off unless you explicitly want it.
    nemotron_reasoning: bool = False
    nvidia_base_url: str = "https://integrate.api.nvidia.com/v1"

    database_url: str = "sqlite:///./data/audit.db"
    uploads_dir: str = "data/uploads"

    # Token budgeting — see token_budget.py. These are the whole reason this
    # project exists as a distinct portfolio piece, so they're named
    # constants surfaced here rather than buried magic numbers.
    max_context_tokens: int = 8000
    reserved_for_completion: int = 1024

    @property
    def max_input_tokens(self) -> int:
        return self.max_context_tokens - self.reserved_for_completion

    @property
    def uploads_path(self) -> Path:
        path = ROOT_DIR / self.uploads_dir
        path.mkdir(parents=True, exist_ok=True)
        return path


settings = Settings()
