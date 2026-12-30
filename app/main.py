from fastapi import FastAPI  # Импортируем FastAPI — главный класс приложения
from fastapi.middleware.cors import CORSMiddleware  # CORS: чтобы статический стенд с GitHub Pages мог обращаться к локальному API

from app.api.routes.generation import router as generation_router  # Маршруты генерации: /models, /generate, /generate/auto
from app.api.routes.health import router as health_router  # Берём router из health.py и даём ему имя health_router (чтобы не путать с другими)
from app.api.routes.ui import router as ui_router  # Страницы приложения: оболочка, схема и стенд из docs/


app = FastAPI(  # Создаём объект приложения — он и есть весь сервис
    title="Model Gateway",  # Заголовок, который покажется в Swagger-документации
    description="Учебный шлюз для работы с языковыми моделями",  # Описание сервиса в Swagger
)

# Стенд может открываться как статика (GitHub Pages) и обращаться к API на localhost
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://vlad19527352.github.io"],
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(ui_router)  # Оболочка с вкладками «Схема | Стенд» и сами страницы
app.include_router(health_router)  # Подключаем группу технических маршрутов: теперь /health доступен
app.include_router(generation_router)  # Подключаем маршруты генерации и реестра моделей
