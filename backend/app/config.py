from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    gemini_api_key: str
    app_api_key: str
    database_url: str = "sqlite:///./job_assistant.db"
    gemini_model: str = "gemini-3.6-flash"
    embedding_model: str = "gemini-embedding-001"

    model_config = SettingsConfigDict(env_file="../.env")


settings = Settings()