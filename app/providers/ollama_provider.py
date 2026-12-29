import httpx2 as httpx  # httpx2 — асинхронный HTTP-клиент, уже используемый в проекте для запросов к шлюзу

from app.domain.errors import (
    InvalidProviderResponseError,
    ProviderRateLimitError,
    ProviderRequestError,
    ProviderUnavailableError,
)
from app.domain.models import (
    GenerationRequest,
    GenerationResult,
    Usage,
)


class OllamaProvider:
    """Адаптер нативного API Ollama (/api/chat) для модели с открытыми весами."""

    name = "ollama"

    def __init__(
        self,
        base_url: str,
        *,
        client: httpx.AsyncClient | None = None,
        keep_alive: str = "5m",
    ) -> None:
        self._base_url = base_url.rstrip("/")  # Адрес Ollama без завершающего слэша, чтобы не было двойных «//»
        self._client = client or httpx.AsyncClient(
            base_url=self._base_url,
            timeout=120.0,  # Локальная модель может думать дольше внешней, поэтому таймаут больше
        )
        self._keep_alive = keep_alive  # Сколько держать модель загруженной в памяти после ответа

    async def generate(
        self,
        request: GenerationRequest,
    ) -> GenerationResult:
        payload = {
            "model": request.model,
            "messages": [
                {
                    "role": message.role.value,
                    "content": message.content,
                }
                for message in request.messages
            ],
            "stream": False,  # Нам нужен один завершённый JSON-ответ, а не поток NDJSON
            "think": False,  # Отключаем блок рассуждений, чтобы токены не уходили на «мысли» модели
            "keep_alive": self._keep_alive,
            "options": {
                "num_predict": request.max_output_tokens,  # Аналог max_output_tokens в Ollama
            },
        }

        try:
            response = await self._client.post("/api/chat", json=payload)
        except httpx.TimeoutException as error:  # Модель не успела ответить за отведённое время
            raise ProviderUnavailableError(self.name) from error
        except httpx.TransportError as error:  # Ollama не запущена, порт закрыт или сеть недоступна
            raise ProviderUnavailableError(self.name) from error

        if response.status_code == 429:  # Ollama не умеет ограничивать частоту, но на всякий случай
            raise ProviderRateLimitError(self.name)
        if response.status_code >= 500:  # Внутренняя ошибка сервера Ollama
            raise ProviderUnavailableError(self.name)
        if response.status_code >= 400:  # Неизвестная модель, неверные параметры и т.п.
            raise ProviderRequestError(self.name)

        try:
            data = response.json()
            if not isinstance(data, dict):
                raise ValueError("Ответ Ollama не является JSON-объектом")

            message = data.get("message")
            if not isinstance(message, dict):
                raise ValueError("В ответе нет объекта message")
            content = message.get("content")
            if not isinstance(content, str) or not content:
                raise ValueError("В ответе нет текста")

            input_tokens = data.get("prompt_eval_count")
            output_tokens = data.get("eval_count")
            if not isinstance(input_tokens, int) or not isinstance(
                output_tokens, int
            ):
                raise ValueError("В ответе нет статистики токенов")

            return GenerationResult(
                provider=self.name,
                model=data.get("model") or request.model,
                text=content,
                usage=Usage(
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    total_tokens=input_tokens + output_tokens,
                ),
                finish_reason=data.get("done_reason") or "unknown",
            )
        except (AttributeError, TypeError, ValueError) as error:
            raise InvalidProviderResponseError(self.name) from error
