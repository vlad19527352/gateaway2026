from app.domain.errors import UnsupportedModelError


async def generate_checked(provider, request, registry, gateways):
    expected_model = registry[provider]
    if request["model"] != expected_model:
        raise UnsupportedModelError(
            provider=provider,
            requested_model=request["model"],
            expected_model=expected_model,
        )
    return await gateways[provider].generate(request)
