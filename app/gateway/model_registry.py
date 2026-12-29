from app.domain.capabilities import (
    CapabilityInfo,
    CapabilityState,
    ModelCapabilities,
)


def build_model_registry(
    openai_model: str,
    anthropic_model: str,
    ollama_model: str | None = None,
    vllm_model: str | None = None,
) -> dict[str, ModelCapabilities]:
    verified_text_generation = CapabilityInfo(
        declared=True,
        verified=CapabilityState.SUPPORTED,
        note="Проверено настоящим запросом в разделе 1.3",
    )
    declared_but_not_verified = CapabilityInfo(
        declared=True,
        verified=CapabilityState.UNKNOWN,
        note=(
            "Возможность описана поставщиком, но ещё не проверена "
            "для выбранной модели через текущий адрес API"
        ),
    )
    local_not_verified = CapabilityInfo(
        declared=True,
        verified=CapabilityState.UNKNOWN,
        note=(
            "Модель с открытыми весами зарегистрирована, "
            "но генерация текста ещё не проверена настоящим запросом"
        ),
    )
    ollama_verified_text_generation = CapabilityInfo(
        declared=True,
        verified=CapabilityState.SUPPORTED,
        note=(
            "Проверено запросом через /generate?provider=ollama 30.12.2026: "
            "qwen3:0.6b вернула категорию delivery за 2 выходных токена"
        ),
    )

    registry: dict[str, ModelCapabilities] = {
        "openai": ModelCapabilities(
            provider="openai",
            model=openai_model,
            text_generation=verified_text_generation,
            structured_output=declared_but_not_verified,
            tools=declared_but_not_verified,
            streaming=declared_but_not_verified,
        ),
        "anthropic": ModelCapabilities(
            provider="anthropic",
            model=anthropic_model,
            text_generation=verified_text_generation,
            structured_output=declared_but_not_verified,
            tools=declared_but_not_verified,
            streaming=declared_but_not_verified,
        ),
    }

    if ollama_model is not None:  # Локальная модель Ollama появляется в реестре только при наличии настроек
        registry["ollama"] = ModelCapabilities(
            provider="ollama",
            model=ollama_model,
            text_generation=ollama_verified_text_generation,
            structured_output=local_not_verified,
            tools=local_not_verified,
            streaming=local_not_verified,
        )

    if vllm_model is not None:  # Модель на GPU-сервере через vLLM — по той же схеме
        registry["vllm"] = ModelCapabilities(
            provider="vllm",
            model=vllm_model,
            text_generation=local_not_verified,
            structured_output=local_not_verified,
            tools=local_not_verified,
            streaming=local_not_verified,
        )

    return registry
