# GigaChat Manager - Универсальный модуль для подключения к GigaChat

Универсальный менеджер для работы с GigaChat API с автоматическим управлением токенами доступа.

## Особенности

- ✅ **Автоматическое обновление токена** - каждые 25 минут (за 5 минут до истечения 30 минут)
- ✅ **Ограничение частоты запросов** - до 10 раз в секунду (0.1 сек между запросами)
- ✅ **Автоматическая обработка ошибок** - при ошибке 401 токен обновляется автоматически
- ✅ **Потокобезопасность** - использование Lock для защиты от одновременных запросов
- ✅ **Гибкая настройка** - поддержка кастомного логгера и пути к сертификату
- ✅ **Простое использование** - один класс для всех операций

## Установка

1. Установите зависимости:
```bash
pip install gigachat python-dotenv
```

2. Скопируйте файл `gigachat_manager.py` в ваш проект

3. (Опционально) Скопируйте SSL сертификат `russian_trusted_root_ca.cer` в директорию проекта

## Использование

### Базовое использование

```python
from gigachat_manager import GigaChatManager
import os
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# Инициализация
credentials = os.getenv("GIGACHAT_CREDENTIALS")
giga = GigaChatManager(credentials=credentials)

# Отправка сообщения
messages = [
    {"role": "user", "content": "Привет! Как дела?"}
]
payload = {"messages": messages}
response = giga.chat(payload)

# Извлечение ответа
if hasattr(response, 'choices') and len(response.choices) > 0:
    answer = response.choices[0].message.content
    print(answer)
```

### Использование с кастомным логгером

```python
import logging
from gigachat_manager import GigaChatManager

# Настройка логгера
logger = logging.getLogger("MyApp")
logger.setLevel(logging.INFO)

# Инициализация с логгером
giga = GigaChatManager(
    credentials="ваш_ключ",
    logger=logger
)
```

### Использование с кастомным путем к сертификату

```python
from pathlib import Path
from gigachat_manager import GigaChatManager

giga = GigaChatManager(
    credentials="ваш_ключ",
    cert_path=Path("/path/to/russian_trusted_root_ca.cer")
)
```

### Использование в асинхронном приложении

```python
import asyncio
from gigachat_manager import GigaChatManager

async def main():
    giga = GigaChatManager(credentials="ваш_ключ")
    
    # Запускаем автоматическое обновление токена
    await giga.start_auto_refresh()
    
    # Используем в асинхронном коде
    messages = [{"role": "user", "content": "Привет!"}]
    payload = {"messages": messages}
    
    # Обертываем синхронный вызов
    response = await asyncio.to_thread(giga.chat, payload)
    
    # Останавливаем обновление при завершении
    giga.stop_auto_refresh()

asyncio.run(main())
```

### Отключение автоматического обновления

```python
giga = GigaChatManager(
    credentials="ваш_ключ",
    auto_refresh=False  # Отключаем автоматическое обновление
)
```

## API

### GigaChatManager

#### `__init__(credentials, cert_path=None, auto_refresh=True, logger=None)`

Инициализация менеджера.

**Параметры:**
- `credentials` (str): Ключ авторизации GigaChat
- `cert_path` (Path, optional): Путь к SSL сертификату
- `auto_refresh` (bool): Автоматически запускать фоновое обновление (по умолчанию True)
- `logger`: Объект логгера для логирования

#### `chat(payload)`

Отправка сообщения в GigaChat.

**Параметры:**
- `payload` (dict): Словарь с сообщениями, например `{"messages": [{"role": "user", "content": "текст"}]}`

**Возвращает:**
- Ответ от GigaChat API

**Исключения:**
- `Exception`: При ошибках авторизации или других ошибках API

#### `get_token()`

Получение текущего токена доступа.

**Возвращает:**
- Токен доступа GigaChat (str)

#### `is_initialized()`

Проверка, инициализирован ли GigaChat и получен ли токен.

**Возвращает:**
- `True` если GigaChat готов к работе, `False` в противном случае

#### `start_auto_refresh()`

Запуск фоновой задачи для автоматического обновления токена (асинхронный метод).

#### `stop_auto_refresh()`

Остановка фоновой задачи обновления токена.

## Примеры использования

### Пример 1: Простой чат-бот

```python
from gigachat_manager import GigaChatManager
import os
from dotenv import load_dotenv

load_dotenv()

giga = GigaChatManager(credentials=os.getenv("GIGACHAT_CREDENTIALS"))

def chat_with_giga(user_message):
    messages = [
        {"role": "system", "content": "Ты вежливый помощник."},
        {"role": "user", "content": user_message}
    ]
    payload = {"messages": messages}
    response = giga.chat(payload)
    return response.choices[0].message.content

# Использование
answer = chat_with_giga("Привет!")
print(answer)
```

### Пример 2: Интеграция в Flask приложение

```python
from flask import Flask, request, jsonify
from gigachat_manager import GigaChatManager
import os

app = Flask(__name__)
giga = GigaChatManager(credentials=os.getenv("GIGACHAT_CREDENTIALS"))

@app.route('/chat', methods=['POST'])
def chat():
    user_message = request.json.get('message')
    messages = [{"role": "user", "content": user_message}]
    payload = {"messages": messages}
    response = giga.chat(payload)
    return jsonify({"answer": response.choices[0].message.content})
```

### Пример 3: Использование в Telegram боте

```python
from telegram import Update
from telegram.ext import Application, MessageHandler, filters
from gigachat_manager import GigaChatManager
import asyncio
import os

giga = GigaChatManager(credentials=os.getenv("GIGACHAT_CREDENTIALS"))

async def handle_message(update: Update, context):
    user_message = update.message.text
    messages = [{"role": "user", "content": user_message}]
    payload = {"messages": messages}
    
    # Обертываем синхронный вызов
    response = await asyncio.to_thread(giga.chat, payload)
    answer = response.choices[0].message.content
    
    await update.message.reply_text(answer)

# При инициализации бота
async def post_init(application):
    await giga.start_auto_refresh()

app = Application.builder().token(os.getenv("TELEGRAM_BOT_TOKEN")).build()
app.post_init = post_init
app.add_handler(MessageHandler(filters.TEXT, handle_message))
app.run_polling()
```

## Требования

- Python 3.7+
- gigachat
- python-dotenv (опционально, для работы с .env файлами)

## Примечания

- Токен доступа действителен 30 минут
- Автоматическое обновление происходит каждые 25 минут
- Запросы на получение токена ограничены до 10 раз в секунду
- Модуль автоматически обрабатывает ошибки авторизации и повторяет запросы

## Лицензия

Свободное использование в любых проектах.




