from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Metadados do serviço (usados na documentação Swagger/OpenAPI)
    APP_NAME: str = "Converter Service"
    APP_VERSION: str = "1.0.0"

    # Configurações da API externa de cotações
    EXCHANGE_API_BASE_URL: str = "https://economia.awesomeapi.com.br/json/last"
    REQUEST_TIMEOUT_SECONDS: float = 3.0

    # Parâmetros dos padrões de resiliência (Retry e Circuit Breaker)
    RETRY_MAX_ATTEMPTS: int = 3
    CIRCUIT_BREAKER_FAIL_MAX: int = 3
    CIRCUIT_BREAKER_RESET_TIMEOUT: int = 30

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()