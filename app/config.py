from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    # Metadados do serviço (usados na documentação Swagger/OpenAPI)
    APP_NAME: str = "Converter Service"
    APP_VERSION: str = "1.0.0"

    # Configurações da API externa de cotações
    EXCHANGE_API_BASE_URL: str = "https://economia.awesomeapi.com.br/json/last"
    REQUEST_TIMEOUT_SECONDS: float = Field(default=3.0, gt=0, allow_inf_nan=False)

    # Parâmetros dos padrões de resiliência (Retry e Circuit Breaker)
    RETRY_MAX_ATTEMPTS: int = Field(default=3, ge=1)
    RETRY_WAIT_SECONDS: float = Field(default=0.2, ge=0, allow_inf_nan=False)
    CIRCUIT_BREAKER_FAIL_MAX: int = Field(default=3, ge=1)
    CIRCUIT_BREAKER_RESET_TIMEOUT: int = Field(default=30, ge=1)
    CACHE_MAX_AGE_SECONDS: int = Field(default=86400, ge=1)
    CACHE_MAX_PAIRS: int = Field(default=256, ge=1)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )
