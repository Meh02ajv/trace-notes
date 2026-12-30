from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    app_name: str = "Trace Notes API"
    environment: str = "development"
    database_url: str = f"sqlite:///{BASE_DIR / 'data' / 'trace_notes.db'}"
    cors_origins: str = "http://localhost:5173,http://localhost:4173"
    max_upload_mb: int = 50
    seed_demo_data: bool = False
    ai_api_key: str = ""
    ai_base_url: str = "https://api.openai.com/v1"
    stt_api_key: str = ""
    stt_base_url: str = ""
    stt_model: str = "whisper-1"
    llm_model: str = "gpt-4o-mini"
    demo_api_key: str = "demo-local-key"
    live_token_secret: str = "change-this-in-production"
    trial_upload_token: str = "local-trial-upload"
    site_base_url: str = "http://localhost:5173"
    controller_name: str = "Trace Notes local operator"
    controller_email: str = "privacy@localhost.invalid"
    dpc_registration_number: str = "Pending before launch"
    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", extra="ignore")

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

settings = Settings()
