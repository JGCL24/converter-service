"""Cálculo da conversão e recuperação da última cotação válida."""

from collections import OrderedDict
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP, localcontext
from threading import RLock

from app.clients.base import Quote, RateProvider, RateUnavailable
from app.config import Settings
from app.schemas import (
    BatchConversionRequest,
    BatchConversionResponse,
    ConvertedItem,
    ConversionRequest,
    ConversionResponse,
    DataSource,
)

class ConverterService:
    def __init__(self, provider: RateProvider, settings: Settings):
        self.provider = provider
        self.settings = settings
        self.cache = OrderedDict()
        self.lock = RLock()

    def is_valid(self, quote):
        age = (datetime.now(timezone.utc) - quote.timestamp).total_seconds()
        return 0 <= age <= self.settings.CACHE_MAX_AGE_SECONDS

    def remove_expired_quotes(self):
        # O chamador mantém o lock enquanto lê ou modifica o cache.
        for pair in list(self.cache):
            if not self.is_valid(self.cache[pair]):
                del self.cache[pair]

    @property
    def cached_pairs(self):
        with self.lock:
            self.remove_expired_quotes()
            return sorted(self.cache)

    def get_quote(self, origin, target):
        pair = f"{origin}-{target}"
        try:
            quote = self.provider.get_quote(origin, target)
            if not self.is_valid(quote):
                raise RateUnavailable("Cotação fora do prazo de validade.")
        except RateUnavailable:
            with self.lock:
                self.remove_expired_quotes()
                quote = self.cache.get(pair)
            if quote is None:
                raise RateUnavailable(
                    f"Sem cotação válida para {pair} no provedor ou no cache."
                ) from None
            return quote, DataSource.CACHE_FALLBACK

        with self.lock:
            self.remove_expired_quotes()
            self.cache[pair] = quote
            self.cache.move_to_end(pair)
            while len(self.cache) > self.settings.CACHE_MAX_PAIRS:
                self.cache.popitem(last=False)
        return quote, DataSource.EXTERNAL_API

    def conversion_quote(self, origin, target):
        if origin == target:
            quote = Quote(Decimal("1"), datetime.now(timezone.utc))
            return quote, DataSource.SAME_CURRENCY
        return self.get_quote(origin, target)

    def convert(self, request: ConversionRequest):
        quote, source = self.conversion_quote(request.from_currency, request.to_currency)

        with localcontext() as context:
            context.prec = 64
            converted = request.amount * quote.rate
            converted = converted.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        return ConversionResponse(
            from_currency=request.from_currency,
            to_currency=request.to_currency,
            original_amount=request.amount,
            converted_amount=converted,
            exchange_rate=quote.rate,
            source=source,
            timestamp=quote.timestamp,
        )

    def convert_batch(self, request: BatchConversionRequest):
        # Cada moeda é consultada uma vez por lote, inclusive no fallback.
        quotes = {}
        results = []

        with localcontext() as context:
            context.prec = 64
            for item in request.items:
                if item.currency not in quotes:
                    quotes[item.currency] = self.conversion_quote(
                        item.currency, request.to_currency
                    )
                quote, source = quotes[item.currency]
                original = item.amount * item.quantity
                converted = (original * quote.rate).quantize(
                    Decimal("0.01"), rounding=ROUND_HALF_UP
                )
                results.append(ConvertedItem(
                    name=item.name,
                    currency=item.currency,
                    unit_amount=item.amount,
                    quantity=item.quantity,
                    original_amount=original,
                    converted_amount=converted,
                    exchange_rate=quote.rate,
                    source=source,
                    timestamp=quote.timestamp,
                ))

            total = sum((item.converted_amount for item in results), Decimal("0.00"))

        return BatchConversionResponse(
            to_currency=request.to_currency,
            items=results,
            total_amount=total,
            used_cache=any(item.source == DataSource.CACHE_FALLBACK for item in results),
        )
