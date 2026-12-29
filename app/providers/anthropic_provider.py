import anthropic

from app.domain.errors import (
    InvalidProviderResponseError,
    ProviderAuthenticationError,
    ProviderRateLimitError,
    ProviderRequestError,
    ProviderUnavailableError,
)


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, client) -> None:
        self._client = client

    @staticmethod
    def _field(source, key, default=None):
        if isinstance(source, dict):
            return source.get(key, default)
        return getattr(source, key, default)

    @staticmethod
    def _error(error_class, error):
        try:
            wrapped = error_class("anthropic")
        except TypeError:
            wrapped = error_class()
        return wrapped

    async def generate(self, request) -> dict:
        raw_messages = self._field(request, "messages", None) or []
        system_parts = []
        messages = []
        for message in raw_messages:
            role = self._field(message, "role")
            role_value = getattr(role, "value", role)
            content = self._field(message, "content")
            if role_value == "system":
                system_parts.append(content)
            elif role_value in ("user", "assistant"):
                messages.append({"role": role_value, "content": content})

        parameters = {
            "model": self._field(request, "model"),
            "max_tokens": self._field(request, "max_output_tokens"),
            "messages": messages,
        }
        if system_parts:
            parameters["system"] = "\n\n".join(system_parts)

        try:
            response = await self._client.messages.create(**parameters)
        except (
            anthropic.AuthenticationError,
            anthropic.PermissionDeniedError,
        ) as error:
            raise self._error(ProviderAuthenticationError, error) from error
        except anthropic.RateLimitError as error:
            raise self._error(ProviderRateLimitError, error) from error
        except (
            anthropic.BadRequestError,
            anthropic.NotFoundError,
            anthropic.UnprocessableEntityError,
        ) as error:
            raise self._error(ProviderRequestError, error) from error
        except (
            anthropic.APIConnectionError,
            anthropic.APITimeoutError,
            anthropic.InternalServerError,
        ) as error:
            raise self._error(ProviderUnavailableError, error) from error

        try:
            content = self._field(response, "content", None)
            usage = self._field(response, "usage", None)
            if usage is None or content is None:
                raise ValueError("В ответе нет текста или статистики")

            texts = []
            for block in content:
                if self._field(block, "type") == "text":
                    block_text = self._field(block, "text")
                    if isinstance(block_text, str):
                        texts.append(block_text)
            text = "".join(texts)
            if not text:
                raise ValueError("В ответе нет текста")

            input_tokens = self._field(usage, "input_tokens")
            output_tokens = self._field(usage, "output_tokens")
            if input_tokens is None or output_tokens is None:
                raise ValueError("В ответе нет статистики")

            return {
                "provider": "anthropic",
                "model": self._field(response, "model"),
                "text": text,
                "usage": {
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "total_tokens": input_tokens + output_tokens,
                },
                "finish_reason": self._field(response, "stop_reason") or "unknown",
            }
        except (AttributeError, TypeError, ValueError) as error:
            raise InvalidProviderResponseError("anthropic") from error
