#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Скрипт для проверки подключения к Telegram API и GigaChat
"""

import os
import sys
from dotenv import load_dotenv
from pathlib import Path

# Загружаем переменные окружения
load_dotenv()

print("=" * 60)
print("ПРОВЕРКА ПОДКЛЮЧЕНИЙ")
print("=" * 60)
print()

# Проверка .env файла
print("[1] Проверка файла .env...")
env_file = Path(".env")
if env_file.exists():
    print("    ✓ Файл .env найден")
else:
    print("    ✗ Файл .env НЕ найден!")
    sys.exit(1)

# Проверка переменных окружения
print("\n[2] Проверка переменных окружения...")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
GIGACHAT_CREDENTIALS = os.getenv("GIGACHAT_CREDENTIALS")

if TELEGRAM_BOT_TOKEN:
    print(f"    ✓ TELEGRAM_BOT_TOKEN найден (длина: {len(TELEGRAM_BOT_TOKEN)})")
else:
    print("    ✗ TELEGRAM_BOT_TOKEN НЕ найден!")

if GIGACHAT_CREDENTIALS:
    print(f"    ✓ GIGACHAT_CREDENTIALS найден (длина: {len(GIGACHAT_CREDENTIALS)})")
else:
    print("    ✗ GIGACHAT_CREDENTIALS НЕ найден!")

# Проверка сертификата
print("\n[3] Проверка SSL сертификата...")
cert_path = Path("russian_trusted_root_ca.cer")
if cert_path.exists():
    print(f"    ✓ Сертификат найден: {cert_path.name}")
else:
    print("    ⚠ Сертификат не найден (может быть не критично)")

# Проверка подключения к Telegram API
print("\n[4] Проверка подключения к Telegram API...")
try:
    from telegram import Bot
    import asyncio
    import httpx
    import functools
    
    # Настраиваем SSL патч для httpx
    original_init = httpx.AsyncClient.__init__
    
    @functools.wraps(original_init)
    def patched_init(self, *args, verify=None, timeout=None, **kwargs):
        if verify is None:
            verify = False
        if timeout is None:
            timeout = httpx.Timeout(30.0, connect=10.0)
        return original_init(self, *args, verify=verify, timeout=timeout, **kwargs)
    
    httpx.AsyncClient.__init__ = patched_init
    
    async def test_telegram():
        try:
            bot = Bot(token=TELEGRAM_BOT_TOKEN)
            me = await bot.get_me()
            print(f"    ✓ Подключение к Telegram успешно!")
            print(f"    ✓ Бот: @{me.username} (ID: {me.id})")
            print(f"    ✓ Имя: {me.first_name}")
            return True
        except Exception as e:
            print(f"    ✗ Ошибка подключения к Telegram: {e}")
            return False
        finally:
            httpx.AsyncClient.__init__ = original_init
    
    if TELEGRAM_BOT_TOKEN:
        result = asyncio.run(test_telegram())
    else:
        print("    ⚠ Пропущено (нет токена)")
        result = None
        
except ImportError:
    print("    ✗ Модуль python-telegram-bot не установлен!")
    result = None
except Exception as e:
    print(f"    ✗ Ошибка: {e}")
    result = None

# Проверка подключения к GigaChat
print("\n[5] Проверка подключения к GigaChat...")
try:
    from gigachat import GigaChat
    import time
    from datetime import datetime, timedelta
    from threading import Lock
    
    if cert_path.exists():
        os.environ['SSL_CERT_FILE'] = str(cert_path)
        os.environ['REQUESTS_CA_BUNDLE'] = str(cert_path)
    
    if GIGACHAT_CREDENTIALS:
        try:
            # Тестируем базовое подключение
            giga = GigaChat(credentials=GIGACHAT_CREDENTIALS)
            token = giga.get_token()
            print(f"    ✓ Подключение к GigaChat успешно!")
            print(f"    ✓ Токен получен (длина: {len(str(token))})")
            
            # Тестируем ограничение частоты запросов (10 раз в секунду)
            print("\n    [5.1] Тест ограничения частоты запросов токена...")
            start_time = time.time()
            for i in range(3):
                token = giga.get_token()
                print(f"        Запрос {i+1}/3 выполнен")
            elapsed = time.time() - start_time
            print(f"    ✓ 3 запроса выполнены за {elapsed:.2f} секунд")
            if elapsed >= 0.2:  # Минимум 0.2 секунды для 3 запросов (0.1 сек между каждым)
                print("    ✓ Ограничение частоты работает корректно")
            else:
                print("    ⚠ Запросы выполнены слишком быстро")
                
        except Exception as e:
            error_str = str(e).lower()
            if '401' in error_str or 'credentials' in error_str:
                print(f"    ✗ Ошибка авторизации: неверный ключ GIGACHAT_CREDENTIALS")
                print(f"    ⚠ Обновите ключ в файле .env")
            else:
                print(f"    ✗ Ошибка подключения к GigaChat: {e}")
    else:
        print("    ⚠ Пропущено (нет credentials)")
        
except ImportError:
    print("    ✗ Модуль gigachat не установлен!")
except Exception as e:
    print(f"    ✗ Ошибка: {e}")

# Итоговый результат
print("\n" + "=" * 60)
print("РЕЗУЛЬТАТ ПРОВЕРКИ")
print("=" * 60)

if TELEGRAM_BOT_TOKEN and GIGACHAT_CREDENTIALS:
    if result:
        print("✓ Все подключения работают! Бот готов к запуску.")
    else:
        print("⚠ Есть проблемы с подключениями. Проверьте логи выше.")
else:
    print("✗ Не все переменные окружения настроены!")

print()

