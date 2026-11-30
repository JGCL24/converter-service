from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field, field_validator


class DataSource(str, Enum):
    EXTERNAL_API = "external_api"
    CACHE_FALLBACK = "cache_fallback"
    SAME_CURRENCY = "same_currency"


class ConversionRequest(BaseModel):
    from_currency: str = Field(
        ...,
        min_length=3,
        max_length=3,
        description="Código ISO da moeda de origem (ex: USD)",
        examples=["USD"],
    )
    to_currency: str = Field(
        ...,
        min_length=3,
        max_length=3,
        description="Código ISO da moeda de destino (ex: BRL)",
        examples=["BRL"],
    )
    amount: float = Field(
        ...,
        gt=0,
        description="Valor monetário a ser convertido (deve ser maior que zero)",
        examples=[100.0],
    )

    @field_validator("from_currency", "to_currency")
    @classmethod
    def normalize_currency_code(cls, value: str) -> str:
        cleaned = value.strip().upper()
        if not cleaned.isalpha():
            raise ValueError("O código da moeda deve conter apenas 3 letras (ex: USD, BRL).")
        return cleaned


class ConversionResponse(BaseModel):
    from_currency: str = Field(..., description="Moeda de origem", examples=["USD"])
    to_currency: str = Field(..., description="Moeda de destino", examples=["BRL"])
    original_amount: float = Field(..., description="Valor original enviado", examples=[100.0])
    converted_amount: float = Field(..., description="Valor final convertido", examples=[580.5])
    exchange_rate: float = Field(..., description="Taxa de câmbio aplicada", examples=[5.805])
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
    status: str = Field(..., description="Estado geral do serviço", examples=["healthy"])
    service: str = Field(..., description="Nome do serviço", examples=["Converter Service"])
    version: str = Field(..., description="Versão atual da API", examples=["1.0.0"])
    circuit_breaker_state: str = Field(
        ...,
        description="Estado atual do Circuit Breaker (closed, open ou half-open)",
        examples=["closed"],
    )
    cached_pairs: list[str] = Field(
        default_factory=list,
        description="Lista de pares de moedas atualmente armazenados em cache",
        examples=[["USD-BRL", "EUR-BRL"]],
    )