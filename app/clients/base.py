"""Porta de integração para trocar provedores sem alterar o conversor."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Protocol


class RateUnavailable(Exception):
    """Falha técnica na obtenção de uma cotação válida."""


class UnsupportedPair(Exception):
    """O provedor não oferece o par solicitado."""


@dataclass(frozen=True)
class Quote:
    rate: Decimal
    timestamp: datetime


class RateProvider(Protocol):
    @property
    def circuit_breaker_state(self) -> str: ...

    def get_quote(self, from_currency: str, to_currency: str) -> Quote: ...
