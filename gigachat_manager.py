#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Универсальный менеджер для подключения к GigaChat API
Автоматически управляет токенами доступа (обновление каждые 25 минут)
Можно использовать в любых проектах

Использование:
    from gigachat_manager import GigaChatManager
    
    # Инициализация
    giga = GigaChatManager(credentials="ваш_ключ")
    
    # Отправка сообщения
    messages = [{"role": "user", "content": "Привет!"}]
    payload = {"messages": messages}
    response = giga.chat(payload)
"""

import os
import time
import traceback
import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from threading import Lock
from typing import Optional, Dict, Any

try:
    from gigachat import GigaChat
except ImportError:
    raise ImportError(
        "Модуль gigachat не установлен. Установите его командой: pip install gigachat"
    )


class GigaChatManager:
    """
    Менеджер для GigaChat с автоматическим обновлением токена доступа.
    
    Токен доступа действителен 30 минут, автоматически обновляется каждые 25 минут.
    Запросы на получение токена ограничены до 10 раз в секунду.
    
    Args:
        credentials: Ключ авторизации GigaChat
        cert_path: Путь к SSL сертификату (опционально)
        auto_refresh: Автоматически запускать фоновое обновление токена (по умолчанию True)
        logger: Объект логгера для логирования (опционально)
    """
    
    def __init__(
        self, 
        credentials: str,
        cert_path: Optional[Path] = None,
        auto_refresh: bool = True,
        logger: Optional[Any] = None
    ):
        self.credentials = credentials
        self.cert_path = cert_path
        self.auto_refresh = auto_refresh
        self.logger = logger
        self.giga = None
        self.token_expires_at = None
        self.token_lock = Lock()
        self.last_token_request_time = 0
        self.min_request_interval = 0.1  # Минимум 0.1 секунды между запросами (10 раз в секунду)
        self.token_lifetime = timedelta(minutes=25)  # Обновляем за 5 минут до истечения 30 минут
        self.refresh_task = None  # Фоновая задача для автоматического обновления
        self._setup_ssl()
        self._initialize()
    
    def _setup_ssl(self):
        """Настройка SSL сертификата"""
        if self.cert_path is None:
            # Пытаемся найти сертификат в текущей директории
            self.cert_path = Path(__file__).parent / "russian_trusted_root_ca.cer"
        
        if self.cert_path and Path(self.cert_path).exists():
            cert_path_str = str(self.cert_path)
            os.environ['SSL_CERT_FILE'] = cert_path_str
            os.environ['REQUESTS_CA_BUNDLE'] = cert_path_str
            if self.logger:
                self.logger.info(f"Используется сертификат: {cert_path_str}")
            else:
                print(f"[OK] Используется сертификат: {Path(cert_path_str).name}")
    
    def _log(self, level: str, message: str, error_details: str = ""):
        """Универсальное логирование"""
        if self.logger:
            if level == "info":
                self.logger.info(message)
            elif level == "error":
                self.logger.error(f"{message} | Детали: {error_details}" if error_details else message)
            elif level == "warning":
                self.logger.warning(message)
        else:
            prefix = {"info": "[INFO]", "error": "[ERROR]", "warning": "[WARN]"}.get(level, "[LOG]")
            print(f"{prefix} {message}")
            if error_details:
                print(f"      Детали: {error_details}")
    
    def _initialize(self):
        """Инициализация GigaChat"""
        try:
            self.giga = GigaChat(credentials=self.credentials)
            # Пробуем получить токен, но не падаем при ошибке авторизации
            try:
                self._refresh_token()
                self._log("info", "GigaChat инициализирован")
            except Exception as token_error:
                error_str = str(token_error).lower()
                if '401' in error_str or 'credentials' in error_str:
                    self._log("error", "GigaChat: неверный ключ авторизации", str(token_error))
                    self._log("warning", "Обновите GIGACHAT_CREDENTIALS")
                    # Устанавливаем флаг, что токен не получен
                    self.token_expires_at = None
                else:
                    raise
        except Exception as e:
            error_msg = f"Ошибка инициализации GigaChat: {str(e)}"
            self._log("error", error_msg, traceback.format_exc())
            raise
    
    def _refresh_token(self):
        """Обновление токена с ограничением частоты запросов"""
        with self.token_lock:
            current_time = time.time()
            # Проверяем, не слишком ли часто запрашиваем токен
            time_since_last = current_time - self.last_token_request_time
            if time_since_last < self.min_request_interval:
                time.sleep(self.min_request_interval - time_since_last)
            
            try:
                self.giga.get_token()
                self.token_expires_at = datetime.now() + self.token_lifetime
                self.last_token_request_time = time.time()
                expires_str = self.token_expires_at.strftime('%H:%M:%S')
                self._log("info", f"Токен GigaChat обновлен, действителен до {expires_str}")
            except Exception as e:
                error_msg = f"Ошибка обновления токена GigaChat: {str(e)}"
                self._log("error", error_msg, traceback.format_exc())
                raise
    
    def _ensure_valid_token(self):
        """Проверка и обновление токена при необходимости"""
        if self.token_expires_at is None:
            # Если токен никогда не был получен, пробуем получить
            try:
                self._refresh_token()
            except Exception as e:
                error_str = str(e).lower()
                if '401' in error_str or 'credentials' in error_str:
                    raise Exception("GigaChat: неверный ключ авторизации. Обновите GIGACHAT_CREDENTIALS")
                raise
        elif datetime.now() >= self.token_expires_at:
            self._log("info", "Токен GigaChat истек или скоро истечет, обновляю...")
            self._refresh_token()
    
    def chat(self, payload: Dict[str, Any]) -> Any:
        """
        Отправка сообщения в GigaChat с автоматическим обновлением токена при ошибках
        
        Args:
            payload: Словарь с сообщениями, например {"messages": [{"role": "user", "content": "текст"}]}
        
        Returns:
            Ответ от GigaChat API
        
        Raises:
            Exception: При ошибках авторизации или других ошибках API
        """
        max_retries = 2
        
        for attempt in range(max_retries):
            try:
                # Проверяем и обновляем токен перед запросом
                self._ensure_valid_token()
                
                # Отправляем запрос
                response = self.giga.chat(payload)
                return response
                
            except Exception as e:
                error_str = str(e).lower()
                
                # Если ошибка авторизации (401) или токен недействителен
                if '401' in error_str or 'unauthorized' in error_str or 'credentials' in error_str:
                    if attempt < max_retries - 1:
                        self._log("warning", f"Ошибка авторизации, попытка обновить токен ({attempt + 1}/{max_retries})")
                        self._refresh_token()
                        continue
                    else:
                        error_msg = f"Не удалось авторизоваться в GigaChat после {max_retries} попыток"
                        self._log("error", error_msg, traceback.format_exc())
                        raise Exception(error_msg) from e
                else:
                    # Другие ошибки - пробрасываем дальше
                    raise
    
    async def start_auto_refresh(self):
        """
        Запуск фоновой задачи для автоматического обновления токена каждые 25 минут
        
        Вызывается автоматически при инициализации, если auto_refresh=True
        """
        if self.token_expires_at is None:
            return  # Не запускаем, если токен не был получен
        
        async def refresh_loop():
            """Цикл автоматического обновления токена"""
            refresh_interval = 25 * 60  # 25 минут в секундах
            while True:
                try:
                    await asyncio.sleep(refresh_interval)
                    # Проверяем, нужно ли обновить токен
                    if self.token_expires_at is not None and datetime.now() >= self.token_expires_at:
                        self._log("info", "Автоматическое обновление токена GigaChat (каждые 25 минут)")
                        # Обновляем токен в отдельном потоке, так как это синхронная операция
                        await asyncio.to_thread(self._refresh_token)
                except asyncio.CancelledError:
                    self._log("info", "Остановка автоматического обновления токена")
                    break
                except Exception as e:
                    error_msg = f"Ошибка при автоматическом обновлении токена: {str(e)}"
                    self._log("error", error_msg, traceback.format_exc())
                    # Продолжаем работу, пробуем обновить через интервал
                    await asyncio.sleep(60)  # Ждем минуту перед следующей попыткой
        
        self.refresh_task = asyncio.create_task(refresh_loop())
        self._log("info", "Запущена фоновая задача автоматического обновления токена (каждые 25 минут)")
    
    def stop_auto_refresh(self):
        """Остановка фоновой задачи обновления токена"""
        if self.refresh_task and not self.refresh_task.done():
            self.refresh_task.cancel()
            self._log("info", "Остановлена фоновая задача обновления токена")
    
    def get_token(self) -> str:
        """
        Получение текущего токена доступа
        
        Returns:
            Токен доступа GigaChat
        """
        self._ensure_valid_token()
        return self.giga.get_token()
    
    def is_initialized(self) -> bool:
        """
        Проверка, инициализирован ли GigaChat и получен ли токен
        
        Returns:
            True если GigaChat готов к работе, False в противном случае
        """
        return self.token_expires_at is not None


# Пример использования
if __name__ == "__main__":
    import os
    from dotenv import load_dotenv
    
    # Загружаем переменные окружения
    load_dotenv()
    
    credentials = os.getenv("GIGACHAT_CREDENTIALS")
    if not credentials:
        print("Ошибка: GIGACHAT_CREDENTIALS не найден в .env файле")
        exit(1)
    
    # Инициализация
    print("Инициализация GigaChatManager...")
    giga = GigaChatManager(credentials=credentials)
    
    if not giga.is_initialized():
        print("Ошибка: GigaChat не инициализирован. Проверьте ключ авторизации.")
        exit(1)
    
    # Пример отправки сообщения
    print("\nОтправка тестового сообщения...")
    try:
        messages = [
            {"role": "user", "content": "Привет! Как дела?"}
        ]
        payload = {"messages": messages}
        response = giga.chat(payload)
        
        if hasattr(response, 'choices') and len(response.choices) > 0:
            answer = response.choices[0].message.content
            print(f"Ответ от GigaChat: {answer}")
        else:
            print(f"Неожиданный формат ответа: {response}")
    except Exception as e:
        print(f"Ошибка при отправке сообщения: {e}")




