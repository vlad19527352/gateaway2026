# vLLM в Google Colab: подготовка учебного кандидата

Инструкция нужна перед запуском `python -m scripts.compare_deployments`:
сценарий начинает измерения с vLLM, поэтому временный адрес туннеля
Colab должен быть действующим.

Адрес туннеля живёт только пока сеанс Colab активен: после закрытия
сеанса его нужно получить заново и снова прописать в `.env`.

## 1. Среда выполнения

В Colab: «Среда выполнения» → «Сменить среду выполнения» →
аппаратный ускоритель **T4 GPU**.

## 2. Запуск сервера vLLM

Имя модели должно совпадать с `VLLM_MODEL` в `.env`
(по умолчанию `qwen3-0.6b-vllm`). Ключ задаём простой ASCII:
кириллица в `Authorization` приводит к `UnicodeEncodeError`.

```python
!pip -q install vllm
!nohup vllm serve Qwen/Qwen3-0.6B --served-model-name qwen3-0.6b-vllm \
    --api-key colab-key --host 127.0.0.1 --port 8000 > /content/vllm.log 2>&1 &
!sleep 60 && tail -5 /content/vllm.log
```

## 3. Проверка сервера

```python
!curl -s http://127.0.0.1:8000/v1/models -H "Authorization: Bearer colab-key"
```

## 4. HTTPS-туннель

```python
!wget -q https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 -O /usr/local/bin/cloudflared && chmod +x /usr/local/bin/cloudflared
!nohup cloudflared tunnel --url http://127.0.0.1:8000 > /content/tunnel.log 2>&1 &
!sleep 15 && grep -o 'https://[a-z0-9-]*\.trycloudflare\.com' /content/tunnel.log | head -1
```

## 5. Настройки в `.env`

```
VLLM_BASE_URL=https://<полученный-адрес>.trycloudflare.com/v1
VLLM_API_KEY=colab-key
```

## 6. Перезапуск шлюза и сравнение

Настройки читаются при импорте, поэтому Model Gateway нужно
перезапустить:

```
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Затем в другом терминале:

```
python -m scripts.compare_deployments
```

Сценарий сначала отправит по одному проверочному запросу
к vLLM, Ollama и OpenAI и только после этого начнёт измеряемые серии
в том же порядке.
