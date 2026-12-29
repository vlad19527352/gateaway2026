from fastapi import APIRouter  # Маршрутизатор для группы запросов о моделях

from app.container import registry  # Реестр профилей подключённых моделей
from app.domain.capabilities import ModelCapabilities  # Профиль модели: provider, model и состояния возможностей


router = APIRouter(prefix="/v1", tags=["models"])  # Группа маршрутов реестра: все пути с префиксом /v1


@router.get("/models", response_model=list[ModelCapabilities])  # GET /v1/models — показать подключённые модели
async def list_models() -> list[ModelCapabilities]:
    return list(registry.values())  # Возвращаем профили из реестра вместе с заявленными и проверенными состояниями
