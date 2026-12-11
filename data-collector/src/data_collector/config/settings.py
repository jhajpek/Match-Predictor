from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

DATA_COLLECTOR_DIR = Path(__file__).resolve().parents[3]
ROOT_DIR = DATA_COLLECTOR_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=DATA_COLLECTOR_DIR / ".env", extra="forbid")

    api_football_key: SecretStr
    data_dir: Path = ROOT_DIR / "data"
    log_dir: Path = DATA_COLLECTOR_DIR / "logs"
    log_level: str = "INFO"
