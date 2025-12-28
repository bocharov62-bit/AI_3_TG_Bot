#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Telegram бот-помощник с интеграцией GigaChat
"""

import os
import traceback
import asyncio
import functools
import httpx
import time
from datetime import datetime, timedelta
from threading import Lock
from dotenv import load_dotenv
from pathlib import Path
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from gigachat import GigaChat
from logger import BotLogger

# Загружаем переменные окружения
load_dotenv()

# Инициализация логгера
logger = BotLogger("bot_log.txt")

# Вывод в консоль
import logging
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
console_formatter = logging.Formatter('%(asctime)s | %(levelname)s | %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
console_handler.setFormatter(console_formatter)
logging.getLogger("TelegramBot").addHandler(console_handler)

# Проверка переменных окружения
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
if not TELEGRAM_BOT_TOKEN:
    error_msg = "TELEGRAM_BOT_TOKEN не найден в .env файле"
    logger.log_error(error_msg)
    print(f"[ERROR] {error_msg}")
    raise ValueError(error_msg)

GIGACHAT_CREDENTIALS = os.getenv("GIGACHAT_CREDENTIALS")
if not GIGACHAT_CREDENTIALS:
    error_msg = "GIGACHAT_CREDENTIALS не найден в .env файле"
    logger.log_error(error_msg)
    print(f"[ERROR] {error_msg}")
    raise ValueError(error_msg)

# Настройка SSL сертификата
cert_path = Path(__file__).parent / "russian_trusted_root_ca.cer"
if cert_path.exists():
    os.environ['SSL_CERT_FILE'] = str(cert_path)
    os.environ['REQUESTS_CA_BUNDLE'] = str(cert_path)
    # Также для httpx (используется python-telegram-bot)
    os.environ['HTTPX_SSL_CERT_FILE'] = str(cert_path)
    logger.log_info(f"Используется сертификат: {cert_path}")
    print(f"[OK] Сертификат: {cert_path.name}")
else:
    logger.log_info("Сертификат не найден")
    print("[WARN] Сертификат не найден")

# Класс для управления GigaChat с автоматическим обновлением токена
class GigaChatManager:
    """Менеджер для GigaChat с автоматическим обновлением токена (действителен 30 минут)"""
    
    def __init__(self, credentials):
        self.credentials = credentials
        self.giga = None
        self.token_expires_at = None
        self.token_lock = Lock()
        self.last_token_request_time = 0
        self.min_request_interval = 0.1  # Минимум 0.1 секунды между запросами (10 раз в секунду)
        self.token_lifetime = timedelta(minutes=25)  # Обновляем за 5 минут до истечения 30 минут
        self.refresh_task = None  # Фоновая задача для автоматического обновления
        self._initialize()
    
    def _initialize(self):
        """Инициализация GigaChat"""
        try:
            self.giga = GigaChat(credentials=self.credentials)
            # Пробуем получить токен, но не падаем при ошибке авторизации
            try:
                self._refresh_token()
                logger.log_info("GigaChat инициализирован")
                print("[OK] GigaChat готов")
            except Exception as token_error:
                error_str = str(token_error).lower()
                if '401' in error_str or 'credentials' in error_str:
                    logger.log_error("GigaChat: неверный ключ авторизации", str(token_error))
                    print("[WARN] GigaChat: неверный ключ авторизации")
                    print("[WARN] Бот запустится, но не сможет отвечать через GigaChat")
                    print("[WARN] Обновите GIGACHAT_CREDENTIALS в файле .env")
                    # Устанавливаем флаг, что токен не получен
                    self.token_expires_at = None
                else:
                    raise
        except Exception as e:
            error_msg = f"Ошибка инициализации GigaChat: {str(e)}"
            logger.log_error(error_msg, traceback.format_exc())
            print(f"[ERROR] {error_msg}")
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
                logger.log_info(f"Токен GigaChat обновлен, действителен до {self.token_expires_at.strftime('%H:%M:%S')}")
                print(f"[OK] Токен GigaChat обновлен")
            except Exception as e:
                error_msg = f"Ошибка обновления токена GigaChat: {str(e)}"
                logger.log_error(error_msg, traceback.format_exc())
                print(f"[ERROR] {error_msg}")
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
                    raise Exception("GigaChat: неверный ключ авторизации. Обновите GIGACHAT_CREDENTIALS в .env")
                raise
        elif datetime.now() >= self.token_expires_at:
            logger.log_info("Токен GigaChat истек или скоро истечет, обновляю...")
            print("[INFO] Обновление токена GigaChat...")
            self._refresh_token()
    
    async def start_auto_refresh(self):
        """Запуск фоновой задачи для автоматического обновления токена каждые 25 минут"""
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
                        logger.log_info("Автоматическое обновление токена GigaChat (каждые 25 минут)")
                        print("[INFO] Автоматическое обновление токена GigaChat...")
                        # Обновляем токен в отдельном потоке, так как это синхронная операция
                        await asyncio.to_thread(self._refresh_token)
                except asyncio.CancelledError:
                    logger.log_info("Остановка автоматического обновления токена")
                    break
                except Exception as e:
                    error_msg = f"Ошибка при автоматическом обновлении токена: {str(e)}"
                    logger.log_error(error_msg, traceback.format_exc())
                    print(f"[ERROR] {error_msg}")
                    # Продолжаем работу, пробуем обновить через интервал
                    await asyncio.sleep(60)  # Ждем минуту перед следующей попыткой
        
        self.refresh_task = asyncio.create_task(refresh_loop())
        logger.log_info("Запущена фоновая задача автоматического обновления токена (каждые 25 минут)")
        print("[OK] Автоматическое обновление токена GigaChat запущено (каждые 25 минут)")
    
    def stop_auto_refresh(self):
        """Остановка фоновой задачи обновления токена"""
        if self.refresh_task and not self.refresh_task.done():
            self.refresh_task.cancel()
            logger.log_info("Остановлена фоновая задача обновления токена")
    
    def chat(self, payload):
        """Отправка сообщения в GigaChat с автоматическим обновлением токена при ошибках"""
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
                        logger.log_info(f"Ошибка авторизации, попытка обновить токен (попытка {attempt + 1}/{max_retries})")
                        print(f"[WARN] Ошибка авторизации, обновляю токен...")
                        self._refresh_token()
                        continue
                    else:
                        error_msg = f"Не удалось авторизоваться в GigaChat после {max_retries} попыток"
                        logger.log_error(error_msg, traceback.format_exc())
                        raise Exception(error_msg) from e
                else:
                    # Другие ошибки - пробрасываем дальше
                    raise

# Инициализация GigaChat с менеджером токенов
giga = None
try:
    giga = GigaChatManager(GIGACHAT_CREDENTIALS)
except Exception as e:
    error_msg = f"Ошибка инициализации GigaChat: {str(e)}"
    logger.log_error(error_msg, traceback.format_exc())
    print(f"[WARN] {error_msg}")
    print("[WARN] Бот запустится, но не сможет отвечать через GigaChat")
    print("[WARN] Обновите GIGACHAT_CREDENTIALS в файле .env для работы с AI")

# Системное сообщение
SYSTEM_MESSAGE = "Ты вежливый и профессиональный личный помощник, работающий в Telegram."


async def start(update: Update, _context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    try:
        user = update.effective_user
        welcome = f"Привет, {user.first_name}! Я твой персональный помощник. Задай мне любой вопрос."
        
        await update.message.reply_text(welcome)
        
        logger.log_info(f"Команда /start от пользователя {user.id}")
        logger.log_message(user.id, user.username or "Unknown", "/start", "IN")
        logger.log_message(user.id, user.username or "Unknown", welcome, "OUT")
        print(f"[OK] /start от {user.id}")
        
    except Exception as e:
        logger.log_error(f"Ошибка в /start: {e}", traceback.format_exc())
        print(f"[ERROR] Ошибка в /start: {e}")


async def handle_message(update: Update, _context: ContextTypes.DEFAULT_TYPE):
    """Обработчик текстовых сообщений"""
    try:
        user = update.effective_user
        if not user:
            logger.log_error("Не удалось получить пользователя из update")
            return
            
        user_message = update.message.text
        if not user_message:
            print("[WARN] Пустое сообщение")
            return
        
        print(f"[MSG] Сообщение от {user.id} ({user.username or 'Unknown'}): {user_message[:50]}")
        logger.log_info(f"Сообщение от {user.id}: {user_message[:50]}")
        logger.log_message(user.id, user.username or "Unknown", user_message, "IN")
        
        # Проверяем наличие GigaChat
        if giga is None:
            bot_response = "Извините, GigaChat не настроен. Проверьте GIGACHAT_CREDENTIALS в файле .env"
            await update.message.reply_text(bot_response)
            logger.log_error("Попытка использовать GigaChat, но он не инициализирован")
            return
        
        # Отправляем "Думаю..."
        thinking_msg = await update.message.reply_text("Думаю...")
        
        # Формируем запрос к GigaChat
        messages = [
            {"role": "system", "content": SYSTEM_MESSAGE},
            {"role": "user", "content": user_message}
        ]
        
        # Формируем payload для GigaChat
        payload = {"messages": messages}
        
        logger.log_gigachat_request(user_message, SYSTEM_MESSAGE)
        print("[GIGACHAT] Запрос к GigaChat...")
        
        # Получаем ответ от GigaChat (оборачиваем синхронный вызов в asyncio.to_thread)
        try:
            response = await asyncio.to_thread(giga.chat, payload)
            print(f"[DEBUG] Ответ получен, тип: {type(response)}")
        except Exception as e:
            error_msg = f"Ошибка при запросе к GigaChat: {str(e)}"
            logger.log_error(error_msg, traceback.format_exc())
            print(f"[ERROR] {error_msg}")
            print(f"[ERROR] Детали: {traceback.format_exc()}")
            bot_response = "Извините, произошла ошибка при обращении к AI. Попробуйте еще раз."
            try:
                await thinking_msg.delete()
            except:
                pass
            await update.message.reply_text(bot_response)
            return
        
        # Извлекаем ответ
        try:
            if hasattr(response, 'choices') and len(response.choices) > 0:
                bot_response = response.choices[0].message.content
            elif hasattr(response, 'content'):
                bot_response = response.content
            elif isinstance(response, str):
                bot_response = response
            else:
                error_details = f"Тип: {type(response)}, Атрибуты: {dir(response)[:10]}"
                logger.log_error("Неожиданная структура ответа GigaChat", error_details)
                print(f"[ERROR] Неожиданная структура ответа: {type(response)}")
                print(f"[ERROR] Ответ: {str(response)[:500]}")
                bot_response = "Извините, не удалось получить ответ."
        except Exception as e:
            error_msg = f"Ошибка при обработке ответа GigaChat: {str(e)}"
            logger.log_error(error_msg, traceback.format_exc())
            print(f"[ERROR] {error_msg}")
            print(f"[ERROR] Traceback: {traceback.format_exc()}")
            bot_response = "Извините, произошла ошибка при обработке ответа."
        
        logger.log_gigachat_response(bot_response)
        print(f"[OK] Ответ получен: {bot_response[:30]}...")
        
        # Удаляем "Думаю..." и отправляем ответ
        try:
            await thinking_msg.delete()
        except:
            pass
        
        await update.message.reply_text(bot_response)
        logger.log_message(user.id, user.username or "Unknown", bot_response, "OUT")
        print(f"[OK] Ответ отправлен пользователю {user.id}")
        
    except Exception as e:
        error_traceback = traceback.format_exc()
        user_id = update.effective_user.id if update and update.effective_user else "Unknown"
        logger.log_error(f"Ошибка обработки сообщения от {user_id}: {e}", error_traceback)
        print(f"[ERROR] Ошибка: {e}")
        
        try:
            if update and update.message:
                await update.message.reply_text("Извините, произошла ошибка. Попробуйте еще раз.")
        except:
            pass


async def error_handler(_update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик ошибок"""
    try:
        error = context.error
        logger.log_error(f"Ошибка в обработчике: {error}", traceback.format_exc())
        print(f"[ERROR] КРИТИЧЕСКАЯ ОШИБКА: {error}")
    except Exception:
        pass


def main():
    """Главная функция"""
    print("\n" + "=" * 60)
    print("ЗАПУСК TELEGRAM БОТА")
    print("=" * 60 + "\n")
    
    logger.log_info("Запуск бота...")
    
    # Сохраняем оригинальный метод для восстановления
    original_init = None
    
    try:
        # Настраиваем SSL для Telegram API
        # python-telegram-bot использует httpx
        # Для Telegram API отключаем проверку SSL, так как это внешний API
        print("[INFO] Создание приложения Telegram...")
        
        # Настраиваем httpx клиент с отключенной проверкой SSL
        # Это необходимо из-за проблем с самоподписанными сертификатами
        # Сохраняем оригинальный метод
        original_init = httpx.AsyncClient.__init__
        
        @functools.wraps(original_init)
        def patched_init(self, *args, verify=None, timeout=None, **kwargs):
            # Для Telegram API отключаем проверку SSL
            if verify is None:
                verify = False
            # Увеличиваем таймаут для предотвращения ошибок таймаута
            if timeout is None:
                timeout = httpx.Timeout(30.0, connect=10.0)
            return original_init(self, *args, verify=verify, timeout=timeout, **kwargs)
        
        # Применяем патч - оставляем активным на все время работы бота
        httpx.AsyncClient.__init__ = patched_init
        
        # Создаем приложение Telegram
        application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
        print("[OK] Приложение создано")
        
        # Регистрируем обработчики
        application.add_handler(CommandHandler("start", start))
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
        application.add_error_handler(error_handler)
        print("[OK] Обработчики зарегистрированы")
        
        # Настраиваем автоматическое обновление токена GigaChat после инициализации
        async def post_init(_application: Application):
            """Функция, вызываемая после инициализации приложения"""
            if giga is not None:
                await giga.start_auto_refresh()
        
        application.post_init = post_init
        
        logger.log_info("Бот запущен")
        print("\n" + "=" * 60)
        print("[OK] БОТ ЗАПУЩЕН И ГОТОВ К РАБОТЕ!")
        print("Ожидаю сообщения...")
        print("=" * 60 + "\n")
        
        # Запускаем polling
        try:
            application.run_polling(
                allowed_updates=Update.ALL_TYPES,
                drop_pending_updates=True
            )
        finally:
            # Останавливаем автоматическое обновление токена
            if giga is not None:
                giga.stop_auto_refresh()
            # Восстанавливаем оригинальный метод только после остановки бота
            if original_init is not None:
                httpx.AsyncClient.__init__ = original_init
        
    except KeyboardInterrupt:
        logger.log_info("Бот остановлен")
        print("\n[WARN] Бот остановлен")
        # Восстанавливаем оригинальный метод при остановке
        if original_init is not None:
            httpx.AsyncClient.__init__ = original_init
    except Exception as e:
        logger.log_error(f"Критическая ошибка: {e}", traceback.format_exc())
        print(f"\n[ERROR] КРИТИЧЕСКАЯ ОШИБКА: {e}")
        # Восстанавливаем оригинальный метод при ошибке
        if original_init is not None:
            httpx.AsyncClient.__init__ = original_init
        raise


if __name__ == "__main__":
    main()
