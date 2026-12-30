from typing import List

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# These were once published in this repository, so anyone could sign in as anyone with them
PUBLISHED_KEYS = {
    "your-secret-key-here-change-in-production",
    "your-super-secret-key-change-in-production",
    "dev-secret-key-change-in-production",
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False, extra="ignore")

    # Application
    app_name: str = "TruthLens AI"
    version: str = "1.0.0"
    debug: bool = False
    secret_key: str

    # Database: DATABASE_URL, or the separate DB_* settings
    database_url: str = ""
    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "truthlens_db"
    db_user: str = "postgres"
    db_password: str = "postgres"

    google_translate_api_key: str = ""

    # Language models. Off by default: they need requirements-models.txt and a download at first start.
    enable_models: bool = False
    bert_model_path: str = "./models_training/saved_models/bert_fake_news.pt"

    # Processing
    max_text_length: int = 50000
    supported_languages: List[str] = ["en", "hi", "es", "fr", "de"]
    max_file_size: int = 10 * 1024 * 1024
    cache_ttl: int = 3600

    # Sites allowed to call the API: ALLOWED_ORIGINS as JSON, or CORS_ORIGINS separated by commas
    allowed_origins: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    cors_origins: str = ""

    log_level: str = "INFO"

    @model_validator(mode="after")
    def fill_in(self):
        if len(self.secret_key) < 32 or self.secret_key in PUBLISHED_KEYS:
            raise ValueError(
                "SECRET_KEY must be your own random value of at least 32 characters. "
                'Make one with: python -c "import secrets; print(secrets.token_hex(32))"'
            )
        if not self.database_url:
            self.database_url = (
                f"postgresql://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}"
            )
        if self.cors_origins:
            self.allowed_origins = [o.strip() for o in self.cors_origins.split(",") if o.strip()]
        return self


settings = Settings()
