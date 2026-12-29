from app.config import load_settings
from app.gateway.model_registry import build_model_registry

settings = load_settings()
registry = build_model_registry(
    openai_model=settings.openai_model,
    anthropic_model=settings.anthropic_model,
)
