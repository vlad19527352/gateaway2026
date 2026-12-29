from fastapi import FastAPI  # Импортируем FastAPI — главный класс приложения

from app.api.routes.generation import router as generation_router  # Маршрут генерации (POST /generate)
from app.api.routes.health import router as health_router  # Берём router из health.py и даём ему имя health_router (чтобы не путать с другими)


app = FastAPI(  # Создаём объект приложения — он и есть весь сервис
    title="Model Gateway",  # Заголовок, который покажется в Swagger-документации
    description="Учебный шлюз для работы с языковыми моделями",  # Описание сервиса в Swagger
)


app.include_router(health_router)  # Подключаем группу технических маршрутов: теперь /health доступен
app.include_router(generation_router)  # Подключаем группу маршрутов генерации: теперь /v1/generate доступен
