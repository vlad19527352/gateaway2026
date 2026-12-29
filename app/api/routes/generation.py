from typing import Literal  # Literal ограничивает допустимые значения параметра provider

from anthropic import AsyncAnthropic  # Асинхронный клиент Anthropic
from fastapi import APIRouter, HTTPException, Query  # Маршрутизатор, HTTP-ошибка и параметр из строки запроса
from openai import AsyncOpenAI  # Асинхронный клиент OpenAI

from app.container import registry, settings  # Настройки и реестр моделей, собранные один раз при импорте
from app.domain.errors import (  # Общие категории ошибок шлюза
    GatewayError,
    ProviderRateLimitError,
    ProviderRequestError,
    ProviderUnavailableError,
    UnsupportedModelError,
)
from app.domain.models import GenerationRequest, GenerationResult  # Общие модели запроса и ответа
from app.gateway.service import ModelGateway  # Шлюз, связывающий запрос с адаптером поставщика
from app.providers.anthropic_provider import AnthropicProvider  # Адаптер Anthropic
from app.providers.openai_provider import OpenAIProvider  # Адаптер OpenAI


ProviderName = Literal["openai", "anthropic"]  # Допустимые значения provider (FastAPI покажет их в Swagger)

gateways: dict[ProviderName, ModelGateway] = {  # Два полностью собранных пути генерации
    "openai": ModelGateway(  # Путь через OpenAI Responses API
        OpenAIProvider(  # Адаптер получает настроенный клиент
            AsyncOpenAI(  # Клиент OpenAI (или ProxyAPI для OpenAI)
                api_key=settings.openai_api_key,
                base_url=settings.openai_base_url,
            )
        ),
        registry["openai"],  # Профиль модели OpenAI из реестра
    ),
    "anthropic": ModelGateway(  # Путь через Anthropic Messages API
        AnthropicProvider(  # Адаптер получает настроенный клиент
            AsyncAnthropic(  # Клиент Anthropic (или ProxyAPI для Anthropic)
                api_key=settings.anthropic_api_key,
                base_url=settings.anthropic_base_url,
            )
        ),
        registry["anthropic"],  # Профиль модели Anthropic из реестра
    ),
}

router = APIRouter(prefix="/v1", tags=["generation"])  # Группа маршрутов генерации: все пути с префиксом /v1


def provider_http_error(  # Единое тело ошибки для всех поставщиков
    error: GatewayError,  # Ошибка шлюза с безопасным сообщением
    status_code: int,  # HTTP-код, который вернём клиенту
) -> HTTPException:
    return HTTPException(
        status_code=status_code,
        detail={
            "message": str(error),
            "retryable": error.retryable,
        },
    )


@router.post("/generate", response_model=GenerationResult)  # POST /v1/generate с ответом GenerationResult
async def generate(
    request: GenerationRequest,  # Тело запроса проверяется Pydantic
    provider: ProviderName = Query(...),  # Поставщик обязателен и ограничен типом ProviderName
) -> GenerationResult:
    try:
        return await gateways[provider].generate(request)  # Передаём запрос выбранному шлюзу
    except (
        UnsupportedModelError,
        ProviderRequestError,
    ) as error:  # Ошибка параметров — вина клиента
        raise provider_http_error(error, 400) from error
    except (
        ProviderRateLimitError,
        ProviderUnavailableError,
    ) as error:  # Временные проблемы поставщика
        raise provider_http_error(error, 503) from error
    except GatewayError as error:  # Прочие известные ошибки внешнего вызова
        raise provider_http_error(error, 502) from error
