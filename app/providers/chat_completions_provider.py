import openai
from openai import AsyncOpenAI

from app.domain.errors import (
    InvalidProviderResponseError,
    ProviderAuthenticationError,
    ProviderRateLimitError,
    ProviderRequestError,
    ProviderUnavailableError,
)
from app.domain.models import (
    GenerationRequest,
    GenerationResult,
    Usage,
)


class ChatCompletionsProvider:
    """Адаптер OpenAI-совместимого Chat Completions API (vLLM и подобные серверы)."""

    def __init__(self, client: AsyncOpenAI, *, name: str) -> None:
        self._client = client  # AsyncOpenAI с base_url, указывающим на OpenAI-совместимый сервер
        self.name = name  # Имя поставщика: по нему видно, кто сформировал ответ

    async def generate(
        self,
        request: GenerationRequest,
    ) -> GenerationResult:
        parameters = {
            "model": request.model,
            "messages": [
                {
                    "role": message.role.value,
                    "content": message.content,
                }
                for message in request.messages
            ],
            "max_tokens": request.max_output_tokens,
            "stream": False,  # Нужен один завершённый ответ, а не поток
        }

        try:
            response = await self._client.chat.completions.create(**parameters)
        except (
            openai.AuthenticationError,
            openai.PermissionDeniedError,
        ) as error:
            raise ProviderAuthenticationError(self.name) from error
        except openai.RateLimitError as error:
            raise ProviderRateLimitError(self.name) from error
        except (
            openai.BadRequestError,
            openai.NotFoundError,
            openai.UnprocessableEntityError,
        ) as error:
            raise ProviderRequestError(self.name) from error
        except (
            openai.APIConnectionError,
            openai.APITimeoutError,
            openai.InternalServerError,
        ) as error:
            raise ProviderUnavailableError(self.name) from error

        try:
            if not response.choices or response.usage is None:
                raise ValueError("В ответе нет выбора или статистики")

            choice = response.choices[0]
            content = choice.message.content
            if not content:
                raise ValueError("В ответе нет текста")

            return GenerationResult(
                provider=self.name,
                model=response.model,
                text=content,
                usage=Usage(
                    input_tokens=response.usage.prompt_tokens,
                    output_tokens=response.usage.completion_tokens,
                    total_tokens=response.usage.total_tokens,
                ),
                finish_reason=choice.finish_reason or "unknown",
            )
        except (AttributeError, IndexError, TypeError, ValueError) as error:
            raise InvalidProviderResponseError(self.name) from error
