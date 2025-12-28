#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Диагностика проблем с ботом
"""

import sys
import traceback

print("=" * 60)
print("ДИАГНОСТИКА БОТА")
print("=" * 60)
print()

# Проверка 1: Импорты
print("1. Проверка импортов...")
try:
    import os
    from dotenv import load_dotenv
    from pathlib import Path
    print("   [OK] Базовые модули импортированы")
except Exception as e:
    print(f"   [ERROR] Ошибка импорта: {e}")
    sys.exit(1)

# Проверка 2: Файл .env
print("\n2. Проверка файла .env...")
env_file = Path(".env")
if env_file.exists():
    print(f"   [OK] Файл .env найден")
    load_dotenv()
else:
    print(f"   [ERROR] Файл .env НЕ найден!")
    print(f"   Создайте файл .env в папке: {Path.cwd()}")
    sys.exit(1)

# Проверка 3: Переменные окружения
print("\n3. Проверка переменных окружения...")
required = {
    "TELEGRAM_BOT_TOKEN": os.getenv("TELEGRAM_BOT_TOKEN"),
    "GIGACHAT_CREDENTIALS": os.getenv("GIGACHAT_CREDENTIALS")
}

all_ok = True
for name, value in required.items():
    if value:
        print(f"   [OK] {name}: найдено ({value[:10]}...)")
    else:
        print(f"   [ERROR] {name}: НЕ НАЙДЕНО")
        all_ok = False

if not all_ok:
    print("\n[ERROR] Не все обязательные переменные найдены!")
    sys.exit(1)

# Проверка 4: Импорт модулей бота
print("\n4. Проверка импорта модулей бота...")
try:
    from telegram import Update
    from telegram.ext import Application
    print("   [OK] python-telegram-bot импортирован")
except Exception as e:
    print(f"   [ERROR] Ошибка импорта telegram: {e}")
    print("   Установите: pip install python-telegram-bot")
    sys.exit(1)

try:
    from gigachat import GigaChat
    print("   [OK] gigachat импортирован")
except Exception as e:
    print(f"   [ERROR] Ошибка импорта gigachat: {e}")
    print("   Установите: pip install gigachat")
    sys.exit(1)

try:
    from logger import BotLogger
    print("   [OK] logger импортирован")
except Exception as e:
    print(f"   [ERROR] Ошибка импорта logger: {e}")
    sys.exit(1)

try:
    from ollama_manager import OllamaManager
    print("   [OK] ollama_manager импортирован")
except Exception as e:
    print(f"   [WARN] Ошибка импорта ollama_manager: {e}")
    print("   Это не критично, Ollama будет недоступен")

# Проверка 5: Попытка запуска бота
print("\n5. Попытка инициализации компонентов...")
try:
    logger = BotLogger("bot_log.txt")
    print("   [OK] Логгер инициализирован")
except Exception as e:
    print(f"   [ERROR] Ошибка инициализации логгера: {e}")
    traceback.print_exc()
    sys.exit(1)

try:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    import httpx
    import functools
    
    # Патч для httpx
    original_init = httpx.AsyncClient.__init__
    @functools.wraps(original_init)
    def patched_init(self, *args, verify=None, timeout=None, **kwargs):
        if verify is None:
            verify = False
        if timeout is None:
            timeout = httpx.Timeout(30.0, connect=10.0)
        return original_init(self, *args, verify=verify, timeout=timeout, **kwargs)
    httpx.AsyncClient.__init__ = patched_init
    
    app = Application.builder().token(token).build()
    print("   [OK] Telegram Application создан")
except Exception as e:
    print(f"   [ERROR] Ошибка создания Application: {e}")
    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 60)
print("[OK] Все проверки пройдены успешно!")
print("Бот должен запуститься. Попробуйте: python bot.py")
print("=" * 60)

