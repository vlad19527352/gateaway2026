from app.domain.errors import (
    ProviderAuthenticationError,
    ProviderRateLimitError,
    ProviderRequestError,
    ProviderUnavailableError,
)


def translate_sdk_error(provider, error):
    import anthropic
    import openai

    sdk = openai if provider == "openai" else anthropic

    if isinstance(error, (sdk.AuthenticationError, sdk.PermissionDeniedError)):
        return ProviderAuthenticationError(provider)
    if isinstance(error, sdk.RateLimitError):
        return ProviderRateLimitError(provider)
    if isinstance(
        error,
        (sdk.BadRequestError, sdk.NotFoundError, sdk.UnprocessableEntityError),
    ):
        return ProviderRequestError(provider)
    if isinstance(
        error,
        (sdk.APIConnectionError, sdk.APITimeoutError, sdk.InternalServerError),
    ):
        return ProviderUnavailableError(provider)
    raise ValueError(
        f"Неизвестная ошибка SDK поставщика {provider}: {type(error).__name__}"
    )
