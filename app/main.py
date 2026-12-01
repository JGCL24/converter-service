from fastapi import FastAPI, HTTPException, Query, status
from pydantic import BaseModel, ValidationError

from app.config import settings
from app.schemas import ConversionRequest, ConversionResponse, HealthResponse
from app.services.converter import (
    InvalidCurrencyError,
    ServiceUnavailableError,
    convert_currency,
    get_cached_pairs,
    get_circuit_breaker_state,
)

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Microserviço reutilizável (API REST) para conversão de moedas em tempo real "
        "com suporte a resiliência (Retry e Circuit Breaker) e fallback em cache. "
        "Aceita códigos de país ISO 3166-1 Alpha-3 (ex: USA, BRA) ou moedas ISO 4217 (ex: USD, BRL)."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
)


class ErrorResponse(BaseModel):
    detail: str | list[dict]


@app.get(
    "/api/v1/convert",
    response_model=ConversionResponse,
    status_code=status.HTTP_200_OK,
    summary="Converte um valor entre duas moedas",
    tags=["Conversão"],
    responses={
        422: {
            "model": ErrorResponse,
            "description": "Código de país/moeda inválido ou não suportado, ou valor menor ou igual a zero",
        },
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": ErrorResponse,
            "description": "API externa indisponível e sem cotação válida em cache para o par",
        },
    },
)
async def convert(
    from_currency: str = Query(
        ...,
        alias="from",
        description=(
            "Código de 3 letras da origem: país ISO 3166-1 Alpha-3 (ex: USA) "
            "ou moeda ISO 4217 (ex: USD)"
        ),
        examples=["USA"],
    ),
    to_currency: str = Query(
        ...,
        alias="to",
        description=(
            "Código de 3 letras do destino: país ISO 3166-1 Alpha-3 (ex: BRA) "
            "ou moeda ISO 4217 (ex: BRL)"
        ),
        examples=["BRA"],
    ),
    amount: float = Query(
        ...,
        description="Valor monetário a ser convertido (deve ser maior que zero)",
        examples=[100.0],
    ),
) -> ConversionResponse:
    try:
        validated_request = ConversionRequest(
            from_currency=from_currency,
            to_currency=to_currency,
            amount=amount,
        )
    except ValidationError as exc:
        # include_context=False remove o objeto ValueError do erro,
        # que não é serializável em JSON e causava HTTP 500
        raise HTTPException(
            status_code=422,
            detail=exc.errors(include_url=False, include_context=False),
        ) from exc

    try:
        return await convert_currency(
            from_curr=validated_request.from_currency,
            to_curr=validated_request.to_currency,
            amount=validated_request.amount,
        )
    except InvalidCurrencyError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc
    except ServiceUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


@app.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Verifica a saúde do serviço e o estado do Circuit Breaker",
    tags=["Monitoramento"],
)
async def health_check() -> HealthResponse:
    breaker_state = get_circuit_breaker_state()
    service_status = "degraded" if breaker_state == "open" else "healthy"

    return HealthResponse(
        status=service_status,
        service=settings.APP_NAME,
        version=settings.APP_VERSION,
        circuit_breaker_state=breaker_state,
        cached_pairs=get_cached_pairs(),
    )