from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from typing import List


class Settings(BaseSettings):
	app_name: str = "Useful APIs"
	app_version: str = "0.1.0"
	environment: str = Field(default="production", validation_alias="ENVIRONMENT")

	replicate_api_token: str | None = Field(default=None, validation_alias="REPLICATE_API_TOKEN")
	turnstile_secret_key: str | None = Field(default=None, validation_alias="TURNSTILE_SECRET_KEY")

	jwt_secret_key: str = Field(default="change-me", validation_alias="JWT_SECRET_KEY")
	jwt_algorithm: str = Field(default="HS256", validation_alias="JWT_ALGORITHM")
	access_token_ttl_minutes: int = Field(default=1440, validation_alias="ACCESS_TOKEN_TTL_MINUTES")

	redis_url: str = Field(default="redis://localhost:6379/0", validation_alias="REDIS_URL")
	daily_free_calls: int = Field(default=3, validation_alias="DAILY_FREE_CALLS")
	rate_limit_namespace: str = Field(default="quota", validation_alias="RATE_LIMIT_NAMESPACE")
	# New: issuance limiter settings
	issuance_limit_namespace: str = Field(default="issue", validation_alias="ISSUANCE_LIMIT_NAMESPACE")
	token_issuance_daily_per_ip: int = Field(default=20, validation_alias="TOKEN_ISSUANCE_DAILY_PER_IP")
	token_issuance_burst_per_minute: int = Field(default=6, validation_alias="TOKEN_ISSUANCE_BURST_PER_MINUTE")

	allowed_origins: List[str] = Field(default_factory=list, validation_alias="ALLOWED_ORIGINS")

	model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", case_sensitive=False)


settings = Settings() 