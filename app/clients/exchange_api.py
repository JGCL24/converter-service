"""Adaptador AwesomeAPI com retry dentro de um Circuit Breaker compartilhado."""

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

import httpx
import pybreaker
from tenacity import Retrying, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.clients.base import Quote, RateUnavailable, UnsupportedPair
from app.config import Settings

class ExchangeAPI:
    def __init__(self, client: httpx.Client, settings: Settings):
        self.client = client
        self.settings = settings
        self.breaker = pybreaker.CircuitBreaker(
            fail_max=settings.CIRCUIT_BREAKER_FAIL_MAX,
            reset_timeout=settings.CIRCUIT_BREAKER_RESET_TIMEOUT,
            exclude=[UnsupportedPair],
            name="awesomeapi",
        )

    @property
    def circuit_breaker_state(self) -> str:
        return self.breaker.current_state

    def get_quote(self, from_currency: str, to_currency: str) -> Quote:
        try:
            return self.breaker.call(self._with_retry, from_currency, to_currency)
        except pybreaker.CircuitBreakerError as exc:
            raise RateUnavailable("Circuito de cotações aberto.") from exc

    def _with_retry(self, from_currency: str, to_currency: str) -> Quote:
        retry = Retrying(
            stop=stop_after_attempt(self.settings.RETRY_MAX_ATTEMPTS),
            wait=wait_exponential(multiplier=self.settings.RETRY_WAIT_SECONDS, max=2),
            retry=retry_if_exception_type(RateUnavailable),
            reraise=True,
        )
        return retry(self._fetch, from_currency, to_currency)

    def _fetch(self, from_currency: str, to_currency: str) -> Quote:
        pair = f"{from_currency}-{to_currency}"
        try:
            response = self.client.get(
                f"{self.settings.EXCHANGE_API_BASE_URL.rstrip('/')}/{pair}",
                timeout=self.settings.REQUEST_TIMEOUT_SECONDS,
            )
            if response.status_code == 404:
                raise UnsupportedPair(f"Par {pair} não suportado pelo provedor.")
            response.raise_for_status()
            data = response.json()[from_currency + to_currency]
            if data["code"] != from_currency or data["codein"] != to_currency:
                raise ValueError("Par divergente na resposta")
            rate = Decimal(data["bid"])
            timestamp = datetime.fromtimestamp(int(data["timestamp"]), tz=timezone.utc)
            if not rate.is_finite() or not Decimal("1e-12") <= rate <= Decimal("1e12"):
                raise ValueError("Taxa fora dos limites")
            age = (datetime.now(timezone.utc) - timestamp).total_seconds()
            if not 0 <= age <= self.settings.CACHE_MAX_AGE_SECONDS:
                raise ValueError("Cotação fora do prazo de validade")
            return Quote(rate=rate, timestamp=timestamp)
        except (
            httpx.HTTPError,
            ValueError,
            KeyError,
            TypeError,
            InvalidOperation,
            OverflowError,
            OSError,
        ) as exc:
            raise RateUnavailable("Provedor de cotações indisponível ou com resposta inválida.") from exc
