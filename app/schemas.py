from datetime import datetime
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DataSource(str, Enum):
    EXTERNAL_API = "external_api"
    CACHE_FALLBACK = "cache_fallback"
    SAME_CURRENCY = "same_currency"


class ConversionRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    from_currency: str = Field(alias="from", description="Moeda de origem, ex.: USD")
    to_currency: str = Field(alias="to", description="Moeda de destino, ex.: BRL")
    amount: Decimal = Field(
        gt=0,
        le=Decimal("1000000000000"),
        max_digits=24,
        decimal_places=8,
        description="Valor positivo, até 1 trilhão e 8 casas decimais",
    )

    @field_validator("from_currency", "to_currency", mode="before")
    @classmethod
    def normalize_currency(cls, value):
        return normalize_currency(value)


class ConversionResponse(BaseModel):
    from_currency: str
    to_currency: str
    original_amount: Decimal
    converted_amount: Decimal = Field(description="Duas casas decimais, ROUND_HALF_UP")
    exchange_rate: Decimal
    source: DataSource
    timestamp: datetime = Field(description="Data UTC da cotação utilizada")


class ConversionItem(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    amount: Decimal = Field(
        gt=0,
        le=Decimal("1000000000000"),
        max_digits=24,
        decimal_places=8,
        description="Valor unitário na moeda de origem",
    )
    currency: str
    quantity: int = Field(default=1, ge=1, le=99, strict=True)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value):
        if not value.strip():
            raise ValueError("Informe o nome do item.")
        return value.strip()

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value):
        return normalize_currency(value)


class BatchConversionRequest(BaseModel):
    to_currency: str
    items: list[ConversionItem] = Field(min_length=1, max_length=100)

    @field_validator("to_currency", mode="before")
    @classmethod
    def normalize_currency(cls, value):
        return normalize_currency(value)


class ConvertedItem(BaseModel):
    name: str
    currency: str
    unit_amount: Decimal
    quantity: int
    original_amount: Decimal
    converted_amount: Decimal
    exchange_rate: Decimal
    source: DataSource
    timestamp: datetime


class BatchConversionResponse(BaseModel):
    to_currency: str
    items: list[ConvertedItem]
    total_amount: Decimal = Field(description="Soma dos itens já arredondados para 2 casas")
    used_cache: bool


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    circuit_breaker_state: str
    cached_pairs: list[str]


def normalize_currency(value):
    if not isinstance(value, str):
        raise ValueError("A moeda deve conter 3 letras, como USD ou BRL.")
    currency = value.strip().upper()
    if len(currency) != 3 or not currency.isascii() or not currency.isalpha():
        raise ValueError("A moeda deve conter 3 letras, como USD ou BRL.")
    return currency
