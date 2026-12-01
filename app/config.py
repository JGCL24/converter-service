from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Metadados do serviço (exibidos na documentação Swagger/OpenAPI)
    APP_NAME: str = "Converter Service"
    APP_VERSION: str = "1.0.0"

    # Padrão de identificação de país (ISO 3166-1 Alpha-3: 3 letras)
    COUNTRY_CODE_STANDARD: str = "ISO-3166-1-ALPHA-3"
    COUNTRY_CODE_LENGTH: int = 3

    # Configurações da API externa de cotações (cobre +160 moedas globais)
    EXCHANGE_API_BASE_URL: str = "https://open.er-api.com/v6/latest"
    REQUEST_TIMEOUT_SECONDS: float = 3.0

    # Parâmetros dos padrões de resiliência (Retry, Circuit Breaker e Cache)
    RETRY_MAX_ATTEMPTS: int = 3
    CIRCUIT_BREAKER_FAIL_MAX: int = 3
    CIRCUIT_BREAKER_RESET_TIMEOUT: int = 30
    CACHE_TTL_SECONDS: int = 3600

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()