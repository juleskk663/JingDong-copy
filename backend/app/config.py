from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "电商 API"
    api_prefix: str = "/api/v1"
    database_url: str = "sqlite:///./ecommerce.db"
    secret_key: str = "change-me-in-production"
    access_token_expire_minutes: int = 60 * 24
    # 退款申请超过该小时数未被商家审核，系统自动视为同意（超时自动通过机制）
    refund_auto_approve_hours: int = 48

    class Config:
        env_file = ".env"


settings = Settings()
