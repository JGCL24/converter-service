from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field, field_validator

from app.config import settings
from app.countries import is_supported_code


class DataSource(str, Enum):
    EXTERNAL_API = "external_api"
    CACHE_FALLBACK = "cache_fallback"
    SAME_CURRENCY = "same_currency"


class ConversionRequest(BaseModel):
    from_currency: str = Field(
        ...,
        min_length=settings.COUNTRY_CODE_LENGTH,
        max_length=settings.COUNTRY_CODE_LENGTH,
        description=(
            f"Código de 3 letras da origem: aceita país no padrão {settings.COUNTRY_CODE_STANDARD} "
            "(ex: USA, BRA) ou moeda ISO 4217 (ex: USD, BRL)"
        ),
        examples=["USA"],
    )
    to_currency: str = Field(
        ...,
        min_length=settings.COUNTRY_CODE_LENGTH,
        max_length=settings.COUNTRY_CODE_LENGTH,
        description=(
            f"Código de 3 letras do destino: aceita país no padrão {settings.COUNTRY_CODE_STANDARD} "
            "(ex: BRA, JPN) ou moeda ISO 4217 (ex: BRL, JPY)"
        ),
        examples=["BRA"],
    )
    amount: float = Field(
        ...,
        gt=0,
        description="Valor monetário a ser convertido (deve ser maior que zero)",
        examples=[100.0],
    )

    @field_validator("from_currency", "to_currency")
    @classmethod
    def validate_and_normalize_code(cls, value: str) -> str:
        cleaned = value.strip().upper()
        if not cleaned.isalpha() or len(cleaned) != settings.COUNTRY_CODE_LENGTH:
            raise ValueError(
                f"O código deve conter exatamente {settings.COUNTRY_CODE_LENGTH} letras "
                f"(padrão {settings.COUNTRY_CODE_STANDARD} ou ISO 4217)."
            )
        if not is_supported_code(cleaned):
            raise ValueError(
                f"Código '{cleaned}' não reconhecido como país ISO 3166-1 Alpha-3 "
                "nem como moeda ISO 4217 suportada."
            )
        return cleaned


class ConversionResponse(BaseModel):
    from_currency: str = Field(
        ...,
        description="Código ISO 4217 da moeda de origem resolvida (ex: USD)",
        examples=["USD"],
    )
    to_currency: str = Field(
        ...,
        description="Código ISO 4217 da moeda de destino resolvida (ex: BRL)",
        examples=["BRL"],
    )
    original_amount: float = Field(..., description="Valor original enviado", examples=[100.0])
    converted_amount: float = Field(..., description="Valor final convertido", examples=[558.0])
    exchange_rate: float = Field(..., description="Taxa de câmbio aplicada", examples=[5.58])
    source: DataSource = Field(
        ...,
        description="Origem da cotação utilizada (api externa, cache de fallback ou mesma moeda)",
        examples=[DataSource.EXTERNAL_API],
    )
    timestamp: datetime = Field(
        ...,
        description="Data e hora (UTC) da cotação utilizada no cálculo",
    )


class HealthResponse(BaseModel):
    status: str = Field(
        ...,
        description="Estado geral do serviço ('healthy' quando operacional ou 'degraded' com Circuit Breaker aberto)",
        examples=["healthy"],
    )
    service: str = Field(..., description="Nome do serviço", examples=["Converter Service"])
    version: str = Field(..., description="Versão atual da API", examples=["1.0.0"])
    circuit_breaker_state: str = Field(
        ...,
        description="Estado atual do Circuit Breaker (closed, open ou half-open)",
        examples=["closed"],
    )
    cached_pairs: list[str] = Field(
        default_factory=list,
        description="Lista de pares de moedas válidos atualmente armazenados em cache",
        examples=[["USD-BRL", "EUR-BRL"]],
    )