from typing import Literal

from anthropic import AsyncAnthropic
from fastapi import APIRouter, HTTPException, Query
from openai import AsyncOpenAI

from app.config import load_settings
from app.domain.capabilities import ModelCapabilities
from app.domain.errors import (
    GatewayError,
    ProviderRateLimitError,
    ProviderRequestError,
    ProviderUnavailableError,
    RoutingConfigurationError,
    UnsupportedModelError,
)
from app.domain.models import GenerationRequest, GenerationResult
from app.domain.routing import (
    RoutedGenerationRequest,
    RoutedGenerationResult,
)
from app.gateway.model_registry import build_model_registry
from app.gateway.routing import ModelRouter, load_routing_policy
from app.gateway.service import ModelGateway
from app.providers.anthropic_provider import AnthropicProvider
from app.providers.chat_completions_provider import ChatCompletionsProvider
from app.providers.ollama_provider import OllamaProvider
from app.providers.openai_provider import OpenAIProvider


ProviderName = Literal["openai", "anthropic", "ollama", "vllm"]

settings = load_settings()
model_registry = build_model_registry(
    openai_model=settings.openai_model,
    anthropic_model=settings.anthropic_model,
    ollama_model=settings.ollama_model,
    vllm_model=settings.vllm_model,
)

gateways: dict[str, ModelGateway] = {
    "openai": ModelGateway(
        OpenAIProvider(
            AsyncOpenAI(
                api_key=settings.openai_api_key,
                base_url=settings.openai_base_url,
            )
        ),
        capabilities=model_registry["openai"],
    ),
    "anthropic": ModelGateway(
        AnthropicProvider(
            AsyncAnthropic(
                api_key=settings.anthropic_api_key,
                base_url=settings.anthropic_base_url,
            )
        ),
        capabilities=model_registry["anthropic"],
    ),
}

if settings.ollama_base_url and settings.ollama_model:  # Локальный провайдер Ollama подключается только при заполненных настройках
    gateways["ollama"] = ModelGateway(
        OllamaProvider(base_url=settings.ollama_base_url),
        capabilities=model_registry["ollama"],
    )

if settings.vllm_base_url and settings.vllm_model:  # Модель на GPU-сервере через vLLM — по тем же правилам
    gateways["vllm"] = ModelGateway(
        ChatCompletionsProvider(
            AsyncOpenAI(
                api_key=settings.vllm_api_key or "not-needed",  # vLLM без --api-key ключ не проверяет, но SDK требует непустой
                base_url=settings.vllm_base_url,
            ),
            name="vllm",
        ),
        capabilities=model_registry["vllm"],
    )

model_router = ModelRouter(
    gateways=gateways,
    policy=load_routing_policy(),
)

router = APIRouter(tags=["generation"])


def provider_http_error(
    error: GatewayError,
    status_code: int,
) -> HTTPException:
    return HTTPException(
        status_code=status_code,
        detail={
            "message": str(error),
            "retryable": error.retryable,
        },
    )


@router.get("/models", response_model=list[ModelCapabilities])
async def models() -> list[ModelCapabilities]:
    return [gateway.capabilities for gateway in gateways.values()]


@router.post("/generate", response_model=GenerationResult)
async def generate(
    request: GenerationRequest,
    provider: ProviderName = Query(...),
) -> GenerationResult:
    gateway = gateways.get(provider)
    if gateway is None:  # Провайдер не настроен в .env — понятная ошибка вместо KeyError
        raise HTTPException(
            status_code=400,
            detail={
                "message": f"Поставщик {provider} не настроен в Model Gateway",
                "retryable": False,
            },
        )
    try:
        return await gateway.generate(request)
    except UnsupportedModelError as error:
        raise provider_http_error(error, 400) from error
    except ProviderRequestError as error:
        raise provider_http_error(error, 400) from error
    except (
        ProviderRateLimitError,
        ProviderUnavailableError,
    ) as error:
        raise provider_http_error(error, 503) from error
    except GatewayError as error:
        raise provider_http_error(error, 502) from error


@router.post(
    "/generate/auto",
    response_model=RoutedGenerationResult,
)
async def generate_automatically(
    request: RoutedGenerationRequest,
) -> RoutedGenerationResult:
    try:
        return await model_router.generate(request)
    except RoutingConfigurationError as error:
        raise provider_http_error(error, 500) from error
    except ProviderRequestError as error:
        raise provider_http_error(error, 400) from error
    except (
        ProviderRateLimitError,
        ProviderUnavailableError,
    ) as error:
        raise provider_http_error(error, 503) from error
    except GatewayError as error:
        raise provider_http_error(error, 502) from error
