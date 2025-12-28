#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Менеджер для подключения к локальной Ollama API
Ollama - локальный сервер для запуска LLM моделей

Использование:
    from ollama_manager import OllamaManager
    
    # Инициализация
    ollama = OllamaManager(base_url="http://localhost:11434", model="llama2")
    
    # Отправка сообщения
    response = await ollama.chat("Привет!")
"""

import asyncio
import traceback
from typing import Optional, Any, Dict
import httpx


class OllamaManager:
    """
    Менеджер для работы с локальной Ollama API.
    
    Ollama обычно работает на http://localhost:11434
    Для Docker используйте host.docker.internal:11434 или имя сервиса
    
    Args:
        base_url: URL Ollama сервера (по умолчанию http://localhost:11434)
        model: Название модели (по умолчанию llama2)
        timeout: Таймаут запросов в секундах (по умолчанию 120)
        logger: Объект логгера для логирования (опционально)
    """
    
    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "gemma3:1b",
        timeout: float = 120.0,
        logger: Optional[Any] = None
    ):
        self.base_url = base_url.rstrip('/')
        self.model = model
        self.timeout = timeout
        self.logger = logger
        self.client = httpx.AsyncClient(timeout=timeout)
        self._is_available = None
    
    def _log(self, level: str, message: str, error_details: str = ""):
        """Универсальное логирование"""
        if self.logger:
            if level == "info":
                self.logger.log_info(message)
            elif level == "error":
                self.logger.log_error(message, error_details)
            elif level == "warning":
                self.logger.log_warning(message)
        else:
            prefix = {"info": "[INFO]", "error": "[ERROR]", "warning": "[WARN]"}.get(level, "[LOG]")
            print(f"{prefix} {message}")
            if error_details:
                print(f"      Детали: {error_details}")
    
    async def check_availability(self) -> bool:
        """
        Проверка доступности Ollama сервера
        
        Returns:
            True если сервер доступен, False в противном случае
        """
        try:
            response = await self.client.get(f"{self.base_url}/api/tags")
            if response.status_code == 200:
                self._is_available = True
                self._log("info", f"Ollama сервер доступен: {self.base_url}")
                return True
            else:
                self._is_available = False
                self._log("warning", f"Ollama сервер вернул статус {response.status_code}")
                return False
        except Exception as e:
            self._is_available = False
            self._log("warning", f"Ollama сервер недоступен: {str(e)}")
            return False
    
    async def chat(
        self,
        user_message: str,
        system_message: Optional[str] = None,
        context: Optional[list] = None
    ) -> str:
        """
        Отправка сообщения в Ollama
        
        Args:
            user_message: Сообщение пользователя
            system_message: Системное сообщение (опционально)
            context: Контекст предыдущих сообщений (опционально)
        
        Returns:
            Ответ от Ollama
        
        Raises:
            Exception: При ошибках подключения или API
        """
        try:
            # Формируем сообщения
            messages = []
            
            if system_message:
                messages.append({"role": "system", "content": system_message})
            
            if context:
                messages.extend(context)
            
            messages.append({"role": "user", "content": user_message})
            
            # Формируем запрос
            payload = {
                "model": self.model,
                "messages": messages,
                "stream": False
            }
            
            self._log("info", f"Ollama запрос | Модель: {self.model} | Сообщение: {user_message[:50]}...")
            
            # Отправляем запрос
            response = await self.client.post(
                f"{self.base_url}/api/chat",
                json=payload
            )
            
            if response.status_code != 200:
                error_msg = f"Ollama вернул статус {response.status_code}: {response.text}"
                self._log("error", error_msg)
                raise Exception(error_msg)
            
            # Парсим ответ
            result = response.json()
            
            if "message" in result and "content" in result["message"]:
                answer = result["message"]["content"]
                self._log("info", f"Ollama ответ: {answer[:200]}...")
                return answer
            else:
                error_msg = f"Неожиданная структура ответа Ollama: {result}"
                self._log("error", error_msg)
                raise Exception(error_msg)
                
        except httpx.TimeoutException:
            error_msg = f"Таймаут при запросе к Ollama (таймаут: {self.timeout}с)"
            self._log("error", error_msg, traceback.format_exc())
            raise Exception(error_msg)
        except httpx.ConnectError as e:
            error_msg = f"Не удалось подключиться к Ollama по адресу {self.base_url}"
            self._log("error", error_msg, str(e))
            raise Exception(f"{error_msg}. Убедитесь, что Ollama запущен.")
        except Exception as e:
            error_msg = f"Ошибка при запросе к Ollama: {str(e)}"
            self._log("error", error_msg, traceback.format_exc())
            raise
    
    async def list_models(self) -> list:
        """
        Получение списка доступных моделей
        
        Returns:
            Список названий моделей
        """
        try:
            response = await self.client.get(f"{self.base_url}/api/tags")
            if response.status_code == 200:
                data = response.json()
                models = [model["name"] for model in data.get("models", [])]
                return models
            else:
                self._log("warning", f"Не удалось получить список моделей: {response.status_code}")
                return []
        except Exception as e:
            self._log("error", f"Ошибка при получении списка моделей: {str(e)}")
            return []
    
    def is_available(self) -> Optional[bool]:
        """
        Проверка, доступен ли Ollama (результат последней проверки)
        
        Returns:
            True/False если проверка была выполнена, None если еще не проверяли
        """
        return self._is_available
    
    async def close(self):
        """Закрытие HTTP клиента"""
        await self.client.aclose()
    
    def __del__(self):
        """Деструктор - закрываем клиент при удалении объекта"""
        try:
            if hasattr(self, 'client'):
                asyncio.create_task(self.client.aclose())
        except:
            pass


# Пример использования
if __name__ == "__main__":
    import asyncio
    import os
    from dotenv import load_dotenv
    
    # Загружаем переменные окружения
    load_dotenv()
    
    async def main():
        # Параметры из .env или значения по умолчанию
        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        model = os.getenv("OLLAMA_MODEL", "gemma3:1b")
        
        print(f"Инициализация OllamaManager...")
        print(f"URL: {base_url}")
        print(f"Модель: {model}")
        
        ollama = OllamaManager(base_url=base_url, model=model)
        
        # Проверяем доступность
        is_available = await ollama.check_availability()
        if not is_available:
            print("Ошибка: Ollama недоступен. Убедитесь, что Ollama запущен.")
            await ollama.close()
            return
        
        # Получаем список моделей
        models = await ollama.list_models()
        print(f"\nДоступные модели: {models}")
        
        # Пример отправки сообщения
        print("\nОтправка тестового сообщения...")
        try:
            system_msg = "Ты вежливый и профессиональный помощник."
            user_msg = "Привет! Как дела?"
            
            response = await ollama.chat(user_msg, system_message=system_msg)
            print(f"\nОтвет от Ollama:\n{response}")
        except Exception as e:
            print(f"Ошибка при отправке сообщения: {e}")
        finally:
            await ollama.close()
    
    asyncio.run(main())

