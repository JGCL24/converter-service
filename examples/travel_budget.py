"""Cliente de viagens: soma despesas locais e converte o orçamento total."""

import argparse
from decimal import Decimal

import httpx

EXPENSES = {
    "Hospedagem": Decimal("400.00"),
    "Alimentação": Decimal("180.00"),
    "Transporte": Decimal("75.50"),
}


def travel_total(client: httpx.Client, target: str) -> dict:
    total = sum(EXPENSES.values(), Decimal("0"))
    response = client.get(
        "/api/v1/convert",
        params={"from": "EUR", "to": target, "amount": str(total)},
    )
    response.raise_for_status()
    return response.json()


def main():
    parser = argparse.ArgumentParser(description="Orçamento de uma viagem à Europa")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--to", default="BRL")
    args = parser.parse_args()
    for name, amount in EXPENSES.items():
        print(f"{name}: EUR {amount}")
    try:
        with httpx.Client(base_url=args.base_url, timeout=30) as client:
            result = travel_total(client, args.to)
        print(f"Total: EUR {result['original_amount']} -> {result['to_currency']} {result['converted_amount']}")
        print(f"Fonte: {result['source']} | Cotação: {result['timestamp']}")
    except httpx.HTTPError as exc:
        parser.exit(1, f"Não foi possível consultar o serviço: {exc}\n")


if __name__ == "__main__":
    main()
