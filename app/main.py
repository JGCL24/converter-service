from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.clients.base import RateUnavailable, UnsupportedPair
from app.clients.exchange_api import ExchangeAPI
from app.config import Settings
from app.schemas import (
    BatchConversionRequest,
    BatchConversionResponse,
    ConversionRequest,
    ConversionResponse,
    HealthResponse,
)
from app.services.converter import ConverterService

WEB_DIRECTORY = Path(__file__).resolve().parent.parent / "examples" / "web"


def create_app(settings=None, service=None):
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app):
        with httpx.Client() as client:
            provider = ExchangeAPI(client, settings)
            app.state.converter = service or ConverterService(provider, settings)
            yield

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="Conversão de moedas com retry, circuit breaker e cache.",
        lifespan=lifespan,
    )
    app.mount("/assets", StaticFiles(directory=WEB_DIRECTORY / "assets"))

    @app.get("/", include_in_schema=False)
    def home():
        return RedirectResponse("/demos/loja")

    @app.get("/demos/loja", include_in_schema=False)
    def store():
        return FileResponse(WEB_DIRECTORY / "loja.html")

    @app.get("/demos/viagem", include_in_schema=False)
    def travel():
        return FileResponse(WEB_DIRECTORY / "viagem.html")

    @app.get(
        "/api/v1/convert",
        response_model=ConversionResponse,
        tags=["Conversão"],
        responses={
            422: {"description": "Entrada inválida ou par não suportado"},
            503: {"description": "Sem cotação válida disponível"},
        },
    )
    def convert(request: Annotated[ConversionRequest, Query()]):
        try:
            return app.state.converter.convert(request)
        except UnsupportedPair as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        except RateUnavailable as error:
            raise HTTPException(status_code=503, detail=str(error)) from error

    @app.post(
        "/api/v1/convert/batch",
        response_model=BatchConversionResponse,
        tags=["Conversão"],
        summary="Converte e totaliza itens em moedas diferentes",
        responses={
            422: {"description": "Lista inválida ou par não suportado"},
            503: {"description": "Lote sem cotação válida para algum par"},
        },
    )
    def convert_batch(request: BatchConversionRequest):
        """Usa uma cotação por par e soma os itens arredondados para duas casas.

        Se um par não puder ser convertido, retorna erro sem total parcial.
        Taxa, origem e timestamp são informados individualmente por item.
        """
        try:
            return app.state.converter.convert_batch(request)
        except UnsupportedPair as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        except RateUnavailable as error:
            raise HTTPException(status_code=503, detail=str(error)) from error

    @app.get("/health", response_model=HealthResponse, tags=["Status"])
    def health():
        converter = app.state.converter
        return HealthResponse(
            status="healthy",
            service=settings.APP_NAME,
            version=settings.APP_VERSION,
            circuit_breaker_state=converter.provider.circuit_breaker_state,
            cached_pairs=converter.cached_pairs,
        )

    return app


app = create_app()
