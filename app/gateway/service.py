from app.domain.models import GenerationRequest, GenerationResult  # Общие модели запроса и ответа шлюза
from app.providers.base import LLMProvider  # Протокол адаптера — шлюз работает только через этот интерфейс


class ModelGateway:  # Класс шлюза: связывает общий запрос с выбранным адаптером поставщика
    def __init__(self, provider: LLMProvider) -> None:  # Конструктор принимает любой объект, соответствующий протоколу LLMProvider
        self._provider = provider  # Сохраняем адаптер в защищённом поле; шлюз не знает его настроек и клиентской библиотеки

    async def generate(  # Асинхронный метод генерации — точка входа шлюза
        self,  # Ссылка на сам объект шлюза
        request: GenerationRequest,  # Уже проверенный общий запрос
    ) -> GenerationResult:  # Общий результат от адаптера
        return await self._provider.generate(request)  # Вызываем одноимённый метод адаптера и возвращаем его результат (пока без доп. логики)
