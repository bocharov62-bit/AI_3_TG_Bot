#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Скрипт для проверки подключения бота к Telegram API
"""

import os
import asyncio
from dotenv import load_dotenv
from telegram import Bot
import httpx
import functools

# Загружаем переменные окружения
load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

if not TELEGRAM_BOT_TOKEN:
    print("[ERROR] TELEGRAM_BOT_TOKEN не найден в .env файле")
    exit(1)

# Патч для httpx (как в bot.py)
original_init = httpx.AsyncClient.__init__

@functools.wraps(original_init)
def patched_init(self, *args, verify=None, timeout=None, **kwargs):
    if verify is None:
        verify = False
    if timeout is None:
        timeout = httpx.Timeout(30.0, connect=10.0)
    return original_init(self, *args, verify=verify, timeout=timeout, **kwargs)

httpx.AsyncClient.__init__ = patched_init

async def test_connection():
    """Тестирует подключение к Telegram API"""
    print("Тестирование подключения к Telegram API...")
    print(f"Токен: {TELEGRAM_BOT_TOKEN[:10]}...")
    
    try:
        bot = Bot(token=TELEGRAM_BOT_TOKEN)
        me = await bot.get_me()
        print(f"\n[OK] Подключение успешно!")
        print(f"Бот: @{me.username}")
        print(f"Имя: {me.first_name}")
        print(f"ID: {me.id}")
        return True
    except Exception as e:
        print(f"\n[ERROR] Ошибка подключения: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        await bot.close()

if __name__ == "__main__":
    result = asyncio.run(test_connection())
    exit(0 if result else 1)

