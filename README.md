# 💱 Currency Converter Service

Microserviço reutilizável (API REST) para conversão de moedas em tempo real, projetado com foco em **baixo acoplamento**, **facilidade de integração** e **resiliência a falhas**.

Desenvolvido como artefato prático da disciplina **QXD0068 - Reuso de Software** (Universidade Federal do Ceará — Campus Quixadá).

---

## 👥 Equipe

| Nome | Matrícula |
| :--- | :---: |
| Sheielle do O Nascimento | 553176 |
| João Gabriel Costa Leandro | 569466 |

---

## 🎯 Sobre o Projeto

Sistemas diferentes — como e-commerces, aplicativos de finanças pessoais ou plataformas de viagens — frequentemente precisam converter valores monetários. Em vez de cada aplicação implementar sua própria integração com APIs de câmbio, lidar com quedas de conexão e gerenciar cache, este serviço centraliza essa responsabilidade em uma API genérica e agnóstica de domínio.

### Por que ele é reutilizável?
* **Agnóstico de domínio:** Recebe moedas e valores numéricos sem depender das regras de negócio do sistema cliente.
* **Independente de tecnologia:** Expõe uma interface REST/JSON documentada em OpenAPI (Swagger), podendo ser consumida por qualquer linguagem ou plataforma.
* **Resiliência encapsulada:** Clientes não precisam tratar *timeouts* ou indisponibilidade do provedor externo de cotações.

---

## ⚙️ Fluxo de Funcionamento e Resiliência

O serviço consome cotações atualizadas da [AwesomeAPI](https://docs.awesomeapi.com.br/api-de-moedas) e aplica dois padrões arquiteturais de resiliência combinados com cache em memória:

1. **Validação da Requisição:** A API recebe a solicitação (ex.: `USD` para `BRL`) e valida os parâmetros com Pydantic.
2. **Circuit Breaker (`pybreaker`):**
   * **Fechado (normal):** Permite a chamada à API externa.
   * **Aberto (falha contínua):** Após atingir o limite de falhas consecutivas configurado, bloqueia novas tentativas externas temporariamente para evitar sobrecarga e lentidão, desviando o fluxo diretamente para o *fallback*.
3. **Retry (`tenacity`):** Caso ocorra um erro temporário ou *timeout* na chamada externa, o serviço refaz a requisição automaticamente com intervalo progressivo antes de considerar a chamada falha.
4. **Caminho Feliz (API Externa):** Com a cotação obtida, o serviço atualiza o cache em memória, calcula a conversão e retorna os dados com `"source": "external_api"`.
5. **Fallback via Cache:** Se a API externa estiver fora do ar ou o circuito estiver aberto, o serviço utiliza a última cotação válida armazenada em cache, retornando `"source": "cache_fallback"`. Caso não haja cache disponível, responde com HTTP `503 Service Unavailable`.

---

## 🛠️ Tecnologias Utilizadas

* **Python 3.10+**
* **FastAPI** — Framework web com geração automática de documentação OpenAPI/Swagger.
* **Uvicorn** — Servidor ASGI para execução da API.
* **HTTPX** — Cliente HTTP para comunicação com a API externa de cotações.
* **Tenacity** — Implementação do padrão *Retry*.
* **PyBreaker** — Implementação do padrão *Circuit Breaker*.
* **Pydantic Settings** — Gerenciamento de configurações via variáveis de ambiente.
* **Pytest** — Testes automatizados.

---

## 📁 Estrutura do Repositório

```text
currency-converter-service/
├── app/
│   ├── main.py              # Inicialização do FastAPI e rotas da API
│   ├── config.py            # Leitura das variáveis de ambiente (.env)
│   ├── schemas.py           # Modelos de validação de entrada e saída
│   ├── clients/
│   │   └── exchange_api.py  # Integração externa com Retry e Circuit Breaker
│   └── services/
│       └── converter.py     # Lógica de conversão e fallback em cache
├── examples/
│   ├── ecommerce_demo.py    # Exemplo de reuso 1: conversão de preço em loja
│   └── travel_budget.py     # Exemplo de reuso 2: orçamento de viagem
├── tests/
│   └── test_converter.py    # Testes unitários e simulação de falhas
├── .env.example             # Modelo de variáveis de ambiente
├── requirements.txt         # Dependências do projeto
└── README.md
```

---

## 🚀 Como Rodar a Aplicação

### Pré-requisitos
* Python 3.10 ou superior instalado
* Git

### 1. Clone o repositório
```bash
git clone [https://github.com/JGCL24/currency-converter-service.git](https://github.com/JGCL24/currency-converter-service.git)
cd currency-converter-service
```

### 2. Crie e ative o ambiente virtual

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Linux / macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Instale as dependências
```bash
pip install -r requirements.txt
```

### 4. Configure as variáveis de ambiente
Crie um arquivo `.env` na raiz do projeto baseado no `.env.example`:

**Windows (PowerShell):**
```powershell
Copy-Item .env.example .env
```

**Linux / macOS:**
```bash
cp .env.example .env
```

Variáveis disponíveis no `.env`:
```env
EXCHANGE_API_BASE_URL=[https://economia.awesomeapi.com.br/json/last](https://economia.awesomeapi.com.br/json/last)
REQUEST_TIMEOUT_SECONDS=3.0
RETRY_MAX_ATTEMPTS=3
CIRCUIT_BREAKER_FAIL_MAX=3
CIRCUIT_BREAKER_RESET_TIMEOUT=30
```

### 5. Inicie o servidor
```bash
uvicorn app.main:app --reload
```

A aplicação estará disponível em:
* **API Base:** `http://127.0.0.1:8000`
* **Documentação Interativa (Swagger):** `http://127.0.0.1:8000/docs`
* **Documentação Alternativa (ReDoc):** `http://127.0.0.1:8000/redoc`

---

## 📡 Principais Endpoints

### Converter Moeda
`GET /api/v1/convert?from=USD&to=BRL&amount=100`

**Exemplo de resposta (`200 OK`):**
```json
{
  "from_currency": "USD",
  "to_currency": "BRL",
  "original_amount": 100.0,
  "converted_amount": 580.5,
  "exchange_rate": 5.805,
  "source": "external_api",
  "timestamp": "2026-11-27T14:30:00Z"
}
```
*(Em caso de indisponibilidade da API externa com cache disponível, o campo `source` retorna `"cache_fallback"`.)*

### Status do Serviço e do Circuit Breaker
`GET /health`

Retorna o estado atual do *Circuit Breaker* (`closed`, `open` ou `half-open`) e os pares de moedas armazenados em cache.

---

## 🔄 Demonstração de Reuso e Testes

Com o servidor rodando em um terminal, abra um segundo terminal (com o `.venv` ativado) para executar os exemplos de sistemas clientes consumindo o serviço:

```bash
python examples/ecommerce_demo.py
python examples/travel_budget.py
```

Para rodar a suíte de testes automatizados:
```bash
pytest
```