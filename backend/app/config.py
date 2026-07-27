from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "电商 API"
    api_prefix: str = "/api/v1"
    database_url: str = "sqlite:///./ecommerce.db"
    secret_key: str = "change-me-in-production"
    access_token_expire_minutes: int = 60 * 24

    class Config:
        env_file = ".env"


settings = Settings()
