# Currency Converter Service

Serviço reutilizável de conversão de moedas, com conversão em lote, totalização,
retry, circuit breaker e cache de fallback. Usa cotações da AwesomeAPI.

Projeto da disciplina **QXD0068 — Reuso de Software**, UFC — Campus Quixadá.

## 👥 Equipe

| Nome | Matrícula |
| :--- | :---: |
| Sheiely do Ó Nascimento | 553176 |
| João Gabriel Costa Leandro | 569466 |


## Executar

Requer Python 3.10 ou superior. Na raiz do projeto, no PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python -m uvicorn app.main:app --reload
```

Em Linux/macOS, ative o ambiente com `source .venv/bin/activate` e copie a
configuração com `cp .env.example .env`.

Os parâmetros de timeout, retry, circuit breaker e cache ficam no `.env`.

## Usar

* **Loja:** http://127.0.0.1:8000/demos/loja
* **Viagem:** http://127.0.0.1:8000/demos/viagem
* **Swagger — documentação da API:** http://127.0.0.1:8000/docs

O Swagger apresenta os endpoints, os campos de entrada e saída e permite executar
as requisições. As duas páginas web usam a mesma operação de conversão em lote.
O backend calcula os subtotais e o total na moeda escolhida.

## Exemplos de terminal

Com o servidor rodando, em outro terminal com o ambiente ativado:

```powershell
python examples/ecommerce_demo.py
python examples/travel_budget.py
```

Para demonstrar falhas, cache, recuperação e conversão em lote **sem internet**
e sem iniciar o servidor:

```powershell
python -m examples.resilience_demo
```

Essa demonstração utiliza cotações simuladas. As páginas web usam o provedor real.

## Relatório

[Relatório técnico — seis páginas](relatorio-tecnico.pdf).

O cache é local ao processo e se perde no reinício. Os exemplos não realizam
compras ou reservas; os valores não incluem impostos ou tarifas de câmbio.
