#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Проверка переменных окружения для бота
"""

import os
from dotenv import load_dotenv
from pathlib import Path

print("=" * 60)
print("ПРОВЕРКА ПЕРЕМЕННЫХ ОКРУЖЕНИЯ")
print("=" * 60)
print()

env_file = Path(".env")
if env_file.exists():
    print(f"[OK] Файл .env найден: {env_file.absolute()}")
    load_dotenv()
else:
    print(f"[ERROR] Файл .env НЕ найден!")
    print(f"Создайте файл .env в папке: {Path.cwd()}")
    exit(1)

print()
print("Проверка обязательных переменных:")
print("-" * 60)

required_vars = {
    "TELEGRAM_BOT_TOKEN": "Токен Telegram бота",
    "GIGACHAT_CREDENTIALS": "Ключ авторизации GigaChat"
}

optional_vars = {
    "YANDEX_FOLDER_ID": "Yandex Folder ID (опционально)",
    "YANDEX_API_KEY": "Yandex API Key (опционально)",
    "OLLAMA_BASE_URL": "URL Ollama сервера (опционально, по умолчанию http://localhost:11434)",
    "OLLAMA_MODEL": "Модель Ollama (опционально, по умолчанию gemma3:1b)"
}

all_ok = True

for var_name, description in required_vars.items():
    value = os.getenv(var_name)
    if value:
        print(f"[OK] {var_name}: {value[:20]}... ({description})")
    else:
        print(f"[ERROR] {var_name}: НЕ НАЙДЕН ({description})")
        all_ok = False

print()
print("Опциональные переменные:")
print("-" * 60)

for var_name, description in optional_vars.items():
    value = os.getenv(var_name)
    if value:
        print(f"[OK] {var_name}: {value} ({description})")
    else:
        default = "http://localhost:11434" if var_name == "OLLAMA_BASE_URL" else "gemma3:1b" if var_name == "OLLAMA_MODEL" else "не задано"
        print(f"[INFO] {var_name}: не задано, будет использовано значение по умолчанию: {default}")

print()
print("=" * 60)
if all_ok:
    print("[OK] Все обязательные переменные найдены!")
    print("Бот должен запуститься успешно.")
else:
    print("[ERROR] Не все обязательные переменные найдены!")
    print("Добавьте недостающие переменные в файл .env")
print("=" * 60)

