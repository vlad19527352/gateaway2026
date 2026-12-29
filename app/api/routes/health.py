from fastapi import APIRouter  # Импортируем APIRouter — класс-«группу» маршрутов, которую потом подключат к приложению


router = APIRouter(tags=["system"])  # Создаём группу маршрутов; tags=["system"] — метка, под которой они попадут в блок Swagger


@router.get("/health")  # Декоратор: этот маршрут отвечает на HTTP-запрос GET по адресу /health
async def health() -> dict[str, str]:  # Асинхронная функция-обработчик; аннотация говорит, что вернётся словарь строк
    return {"status": "ok"}  # Возвращаем JSON-ответ; FastAPI сам превратит словарь в {"status":"ok"}
