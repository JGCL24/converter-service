"""Execute como módulo: python -m examples.resilience_demo. Não usa a internet."""

from datetime import datetime, timezone
from decimal import Decimal
from time import sleep

from fastapi.testclient import TestClient
import httpx

from app.clients.exchange_api import ExchangeAPI
from app.config import Settings
from app.main import create_app
from app.services.converter import ConverterService
from examples.ecommerce_demo import product_price
from examples.travel_budget import travel_total


def main():
    state = {"online": True, "calls": 0}

    def upstream(request: httpx.Request):
        state["calls"] += 1
        if not state["online"]:
            return httpx.Response(503)
        pair = request.url.path.rsplit("/", 1)[-1]
        origin, target = pair.split("-")
        quote = {
            "code": origin,
            "codein": target,
            "bid": "5.80" if origin == "USD" else "6.20",
            "timestamp": str(int(datetime.now(timezone.utc).timestamp())),
        }
        return httpx.Response(200, json={origin + target: quote})

    settings = Settings(
        _env_file=None,
        RETRY_MAX_ATTEMPTS=2,
        RETRY_WAIT_SECONDS=0,
        CIRCUIT_BREAKER_FAIL_MAX=2,
        CIRCUIT_BREAKER_RESET_TIMEOUT=1,
    )
    with httpx.Client(transport=httpx.MockTransport(upstream)) as external:
        provider = ExchangeAPI(external, settings)
        service = ConverterService(provider, settings)
        with TestClient(create_app(settings, service)) as client:
            print("Cotações SIMULADAS; apenas o transporte externo é substituído.\n")
            print("1. Loja:", product_price(client, Decimal("49.90"), "BRL"))
            print("2. Viagem:", travel_total(client, "BRL"))
            state["online"] = False
            params = {"from": "USD", "to": "BRL", "amount": "100"}
            steps = [
                "3. Falha -> cache",
                "4. Falha -> abre circuito",
                "5. Circuito bloqueia chamadas",
            ]
            for label in steps:
                result = client.get("/api/v1/convert", params=params)
                print(
                    label,
                    result.status_code,
                    result.json()["source"],
                    "circuito:", provider.circuit_breaker_state,
                    "chamadas externas:", state["calls"],
                )
            result = client.get(
                "/api/v1/convert",
                params={"from": "GBP", "to": "BRL", "amount": "10"},
            )
            print("6. Par sem cache:", result.status_code, result.json())
            state["online"] = True
            sleep(1.1)
            result = client.get("/api/v1/convert", params=params)
            print(
                "7. Tentativa após cooldown -> recuperação:",
                result.json()["source"],
                "circuito:", provider.circuit_breaker_state,
            )
            print("8. Health:", client.get("/health").json())
            batch = {
                "to_currency": "BRL",
                "items": [
                    {"name": "Fone", "amount": "49.90", "currency": "USD", "quantity": 2},
                    {"name": "Mouse", "amount": "19.90", "currency": "EUR"},
                    {"name": "Teclado", "amount": "39.90", "currency": "USD"},
                ],
            }
            calls_before = state["calls"]
            result = client.post("/api/v1/convert/batch", json=batch)
            print("9. Carrinho em USD e EUR:", result.json())
            print("Consultas para três itens:", state["calls"] - calls_before)
            state["online"] = False
            result = client.post("/api/v1/convert/batch", json=batch)
            print("10. Carrinho com cache de fallback:", result.json())


if __name__ == "__main__":
    main()
