import os  # Модуль os нужен, чтобы читать переменные окружения через os.getenv()
from dataclasses import dataclass  # dataclass — декоратор, автоматически создающий класс данных (__init__, __repr__, сравнение)

from dotenv import load_dotenv  # load_dotenv читает файл .env и кладёт его значения в переменные окружения процесса


@dataclass(frozen=True, slots=True)  # Класс данных: frozen=True запрещает менять поля после создания, slots=True экономит память
class Settings:  # Объект настроек: собирает все параметры подключения к поставщикам в одном месте
    openai_api_key: str  # Секретный ключ OpenAI (или ProxyAPI для OpenAI-запросов)
    anthropic_api_key: str  # Секретный ключ Anthropic (или ProxyAPI для Anthropic-запросов)
    openai_model: str  # Название модели OpenAI по умолчанию
    anthropic_model: str  # Название модели Anthropic по умолчанию
    openai_base_url: str  # Базовый адрес API OpenAI (клиент сам добавит /responses)
    anthropic_base_url: str  # Базовый адрес API Anthropic (клиент сам добавит /v1/messages)
    ollama_base_url: str | None = None  # Адрес локальной Ollama; None — провайдер выключен
    ollama_model: str | None = None  # Имя модели с открытыми весами в Ollama (например, qwen3:0.6b)
    vllm_base_url: str | None = None  # Адрес OpenAI-совместимого API vLLM; None — провайдер выключен
    vllm_model: str | None = None  # Имя модели, поднятой на GPU-сервере через vLLM
    vllm_api_key: str = ""  # Ключ vLLM, если сервер запущен с --api-key; может быть пустым


def load_settings() -> Settings:  # Функция загрузки и проверки настроек при старте приложения
    load_dotenv()  # Загружаем пары «ключ=значение» из файла .env в переменные окружения

    values = {  # Собираем все нужные переменные в словарь, чтобы проверить их одним циклом
        "OPENAI_API_KEY": os.getenv("OPENAI_API_KEY", ""),  # Ключ OpenAI; если переменной нет — пустая строка
        "ANTHROPIC_API_KEY": os.getenv("ANTHROPIC_API_KEY", ""),  # Ключ Anthropic; по умолчанию пустая строка
        "OPENAI_MODEL": os.getenv("OPENAI_MODEL", ""),  # Модель OpenAI; по умолчанию пустая строка
        "ANTHROPIC_MODEL": os.getenv("ANTHROPIC_MODEL", ""),  # Модель Anthropic; по умолчанию пустая строка
        "OPENAI_BASE_URL": os.getenv("OPENAI_BASE_URL", ""),  # Базовый адрес OpenAI; по умолчанию пустая строка
        "ANTHROPIC_BASE_URL": os.getenv("ANTHROPIC_BASE_URL", ""),  # Базовый адрес Anthropic; по умолчанию пустая строка
    }
    missing = [name for name, value in values.items() if not value]  # Список имён переменных, которые пустые или отсутствуют
    if missing:  # Если что-то не заполнено — дальше работать нельзя
        raise RuntimeError(  # Останавливаем приложение с понятной ошибкой до первого платного запроса
            "Не заполнены переменные окружения: " + ", ".join(missing)  # В тексте ошибки перечисляем конкретные имена
        )

    ollama_base_url = os.getenv("OLLAMA_BASE_URL", "").strip()  # Адрес Ollama; пустая строка — локальный провайдер не включён
    ollama_model = os.getenv("OLLAMA_MODEL", "").strip()  # Имя модели Ollama; пустая строка — провайдер не включён
    if bool(ollama_base_url) != bool(ollama_model):  # Провайдер включается только парой настроек
        raise RuntimeError(  # Половина настроек — почти наверняка забытая переменная в .env
            "Для провайдера ollama нужно задать обе переменные: OLLAMA_BASE_URL и OLLAMA_MODEL"
        )

    vllm_base_url = os.getenv("VLLM_BASE_URL", "").strip()  # Адрес vLLM; пустая строка — GPU-провайдер не включён
    vllm_model = os.getenv("VLLM_MODEL", "").strip()  # Имя модели в vLLM; пустая строка — провайдер не включён
    if bool(vllm_base_url) != bool(vllm_model):  # Та же проверка пары для vLLM
        raise RuntimeError(  # Неполная конфигурация vLLM
            "Для провайдера vllm нужно задать обе переменные: VLLM_BASE_URL и VLLM_MODEL"
        )

    return Settings(  # Возвращаем готовый неизменяемый объект настроек
        openai_api_key=values["OPENAI_API_KEY"],  # Ключ OpenAI из словаря
        anthropic_api_key=values["ANTHROPIC_API_KEY"],  # Ключ Anthropic из словаря
        openai_model=values["OPENAI_MODEL"],  # Модель OpenAI из словаря
        anthropic_model=values["ANTHROPIC_MODEL"],  # Модель Anthropic из словаря
        openai_base_url=values["OPENAI_BASE_URL"],  # Базовый адрес OpenAI из словаря
        anthropic_base_url=values["ANTHROPIC_BASE_URL"],  # Базовый адрес Anthropic из словаря
        ollama_base_url=ollama_base_url or None,  # Пара пустых строк превращается в None — провайдер выключен
        ollama_model=ollama_model or None,  # Модель Ollama или None
        vllm_base_url=vllm_base_url or None,  # Адрес vLLM или None
        vllm_model=vllm_model or None,  # Модель vLLM или None
        vllm_api_key=os.getenv("VLLM_API_KEY", "").strip(),  # Необязательный ключ vLLM
    )
