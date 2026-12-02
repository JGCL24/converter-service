"""Cliente de loja: a regra de preço fica no consumidor, não no serviço."""

import argparse
from decimal import Decimal

import httpx


def product_price(client: httpx.Client, amount: Decimal, target: str) -> dict:
    response = client.get(
        "/api/v1/convert",
        params={"from": "USD", "to": target, "amount": str(amount)},
    )
    response.raise_for_status()
    return response.json()


def main():
    parser = argparse.ArgumentParser(description="Preço de um produto em outra moeda")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--to", default="BRL")
    args = parser.parse_args()
    try:
        with httpx.Client(base_url=args.base_url, timeout=30) as client:
            result = product_price(client, Decimal("49.90"), args.to)
        print(f"Fone de ouvido: USD 49.90 -> {result['to_currency']} {result['converted_amount']}")
        print(f"Fonte: {result['source']} | Cotação: {result['timestamp']}")
    except httpx.HTTPError as exc:
        parser.exit(1, f"Não foi possível consultar o serviço: {exc}\n")


if __name__ == "__main__":
    main()
