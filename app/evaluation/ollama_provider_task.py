from app.domain.errors import (
    InvalidProviderResponseError,
    ProviderRequestError,
    ProviderUnavailableError,
)


def _is_request_error(error: BaseException) -> bool:
    # В разных окружениях клиент может быть из httpx2 или httpx,
    # поэтому тип сетевой ошибки определяем по имени класса в иерархии.
    return any(
        cls.__name__ in {"RequestError", "TransportError"}
        for cls in type(error).__mro__
    )


class OllamaProvider:
    name = "ollama"

    def __init__(self, client) -> None:
        self._client = client

    async def generate(self, request: dict) -> dict:
        payload = {
            "model": request["model"],
            "messages": [
                {"role": message["role"], "content": message["content"]}
                for message in request["messages"]
            ],
            "stream": False,
            "think": False,
            "keep_alive": "5m",
            "options": {"num_predict": request["max_output_tokens"]},
        }

        try:
            response = await self._client.post("/api/chat", json=payload)
        except Exception as error:
            if _is_request_error(error):
                raise ProviderUnavailableError("ollama") from error
            raise

        if response.status_code >= 500:
            raise ProviderUnavailableError("ollama")
        if 400 <= response.status_code < 500:
            raise ProviderRequestError("ollama")

        try:
            data = response.json()
            model = data["model"]
            text = data["message"]["content"]
            input_tokens = int(data["prompt_eval_count"])
            output_tokens = int(data["eval_count"])
        except (KeyError, TypeError, ValueError) as error:
            raise InvalidProviderResponseError("ollama") from error

        if not isinstance(model, str) or not model:
            raise InvalidProviderResponseError("ollama")
        if not isinstance(text, str) or not text.strip():
            raise InvalidProviderResponseError("ollama")

        return {
            "provider": "ollama",
            "model": model,
            "text": text,
            "usage": {
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "total_tokens": input_tokens + output_tokens,
            },
            "finish_reason": data.get("done_reason") or "unknown",
        }
