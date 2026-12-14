
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str
    jwt_secret: str

    jwt_expire_minutes: int = 1440
    upload_dir: str = "static/uploads"


settings = Settings()
