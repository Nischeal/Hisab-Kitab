from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg2://hisab_kitab:hisab_kitab@localhost:5432/hisab_kitab"
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 10080
    esewa_sandbox_base_url: str = "https://rc-epay.esewa.com.np"
    esewa_merchant_code: str = "EPAYTEST"


settings = Settings()
