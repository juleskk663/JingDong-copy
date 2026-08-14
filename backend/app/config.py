from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# 始终从 backend/.env 加载，不依赖启动时的当前工作目录
_ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "电商 API"
    api_prefix: str = "/api/v1"
    database_url: str = "sqlite:///./ecommerce.db"
    secret_key: str = "change-me-in-production"
    access_token_expire_minutes: int = 60 * 24
    reset_token_expire_minutes: int = 30
    # 退款申请超过该小时数未被商家审核，系统自动视为同意（超时自动通过机制）
    refund_auto_approve_hours: int = 48
    # 客服会话超过该分钟数无消息往来则自动结束
    cs_idle_minutes: int = 10

    # 对外访问地址（重置链接用；真机/邮箱打开请改成局域网 IP）
    public_base_url: str = "http://127.0.0.1:8000"

    # QQ 邮箱 SMTP（授权码，不是 QQ 登录密码）
    smtp_host: str = "smtp.qq.com"
    smtp_port: int = 465
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from_name: str = "电商平台"
    # true：SMTP 未配置或发送失败时，接口额外返回 reset_url 便于本地调试
    mail_debug: bool = False


settings = Settings()
