#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Файл для подключения к GigaChat API
Использует переменные окружения из .env файла
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Загружаем переменные окружения из .env файла
load_dotenv()

try:
    from gigachat import GigaChat
except ImportError:
    raise ImportError(
        "Модуль gigachat не установлен. Установите его командой: pip install gigachat"
    )

# Получаем ключ авторизации из переменной окружения
GIGACHAT_CREDENTIALS = os.getenv("GIGACHAT_CREDENTIALS")

if not GIGACHAT_CREDENTIALS:
    raise ValueError(
        "GIGACHAT_CREDENTIALS не найден в .env файле. "
        "Пожалуйста, создайте .env файл с вашим ключом авторизации GigaChat."
    )

# Настройка SSL сертификата (если требуется)
cert_path = Path(__file__).parent / "russian_trusted_root_ca.cer"

if cert_path.exists():
    # Устанавливаем переменные окружения для использования сертификата
    os.environ['SSL_CERT_FILE'] = str(cert_path)
    os.environ['REQUESTS_CA_BUNDLE'] = str(cert_path)
    print(f"[OK] Используется сертификат: {cert_path.name}")
else:
    print("[WARN] Сертификат russian_trusted_root_ca.cer не найден. Используется стандартная проверка SSL.")

# Инициализация GigaChat
try:
    giga = GigaChat(credentials=GIGACHAT_CREDENTIALS)
    print("[OK] GigaChat успешно инициализирован")
except Exception as e:
    raise RuntimeError(f"Ошибка инициализации GigaChat: {str(e)}")


# Пример использования:
if __name__ == "__main__":
    # Пример получения токена
    try:
        token = giga.get_token()
        print(f"[OK] Токен получен: {token[:50]}...")
    except Exception as e:
        print(f"[ERROR] Ошибка получения токена: {e}")
    
    # Пример отправки сообщения
    try:
        messages = [
            {"role": "user", "content": "Привет! Как дела?"}
        ]
        payload = {"messages": messages}
        response = giga.chat(payload)
        
        if hasattr(response, 'choices') and len(response.choices) > 0:
            answer = response.choices[0].message.content
            print(f"[OK] Ответ от GigaChat: {answer}")
        else:
            print(f"[WARN] Неожиданный формат ответа: {response}")
    except Exception as e:
        print(f"[ERROR] Ошибка при отправке сообщения: {e}")






