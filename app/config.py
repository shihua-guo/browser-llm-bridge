from pydantic_settings import BaseSettings
from pydantic import Field
import json


class Settings(BaseSettings):
    BRIDGE_HOST: str = "127.0.0.1"
    BRIDGE_PORT: int = 8787
    BRIDGE_API_KEY: str = "dev-local-key"

    CHAT_PAGE_URL: str = ""
    BROWSER_HEADLESS: bool = False
    BROWSER_CHANNEL: str = "msedge"
    BROWSER_EXECUTABLE_PATH: str = ""
    BROWSER_USER_DATA_DIR: str = ".browser-profile"

    CHAT_INPUT_SELECTOR: str = "textarea"
    CHAT_SEND_SELECTOR: str = "button[type='submit']"
    CHAT_RESPONSE_SELECTOR: str = ".assistant-message:last-child"

    DEFAULT_MODEL: str = "browser-qwen"
    MODEL_MAP_JSON: str = Field(default='{"browser-qwen":"Qwen-V3.5-27B"}')
    REQUEST_TIMEOUT_SECONDS: int = 120
    POLL_INTERVAL_MS: int = 500
    MAX_CONCURRENCY: int = 1

    @property
    def model_map(self) -> dict[str, str]:
        try:
            return json.loads(self.MODEL_MAP_JSON)
        except Exception:
            return {"browser-qwen": "Qwen-V3.5-27B"}

    @property
    def chat_api_headers(self) -> dict[str, str]:
        try:
            data = json.loads(self.CHAT_API_HEADERS_JSON or "{}")
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    @property
    def chat_api_response_paths(self) -> list[str]:
        return [p.strip() for p in (self.CHAT_API_RESPONSE_PATHS or "").split(",") if p.strip()]

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
