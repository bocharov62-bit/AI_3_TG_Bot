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
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
from gigachat import GigaChat
from yandex_cloud_ml_sdk import YCloudML
from logger import BotLogger
from ollama_manager import OllamaManager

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
print("\n" + "=" * 60)
print("ПРОВЕРКА КОНФИГУРАЦИИ")
print("=" * 60)

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
if not TELEGRAM_BOT_TOKEN:
    error_msg = "TELEGRAM_BOT_TOKEN не найден в .env файле"
    logger.log_error(error_msg)
    print(f"\n[ERROR] {error_msg}")
    print("[INFO] Создайте файл .env в корне проекта и добавьте:")
    print("       TELEGRAM_BOT_TOKEN=ваш_токен_бота")
    print("\nПолучите токен у @BotFather в Telegram")
    raise ValueError(error_msg)
else:
    print(f"[OK] TELEGRAM_BOT_TOKEN найден: {TELEGRAM_BOT_TOKEN[:10]}...")

GIGACHAT_CREDENTIALS = os.getenv("GIGACHAT_CREDENTIALS")
if not GIGACHAT_CREDENTIALS:
    error_msg = "GIGACHAT_CREDENTIALS не найден в .env файле"
    logger.log_error(error_msg)
    print(f"\n[ERROR] {error_msg}")
    print("[INFO] Добавьте в файл .env:")
    print("       GIGACHAT_CREDENTIALS=ваш_ключ_gigachat")
    print("\nПолучите ключ на https://developers.sber.ru/gigachat")
    raise ValueError(error_msg)
else:
    print(f"[OK] GIGACHAT_CREDENTIALS найден")
print("=" * 60 + "\n")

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

# Словарь для хранения выбора пользователей (GigaChat, YandexGPT или Ollama)
user_service_choice = {}  # {user_id: "gigachat", "yandexgpt" или "ollama"}


def get_service_keyboard(user_id: int) -> InlineKeyboardMarkup:
    """Создает inline клавиатуру для выбора сервиса"""
    current_choice = user_service_choice.get(user_id, "gigachat")
    keyboard = []
    
    gigachat_button = InlineKeyboardButton(
        f"{'✅ ' if current_choice == 'gigachat' else ''}GigaChat",
        callback_data="service_gigachat"
    )
    
    if yandex_sdk is not None:
        yandex_button = InlineKeyboardButton(
            f"{'✅ ' if current_choice == 'yandexgpt' else ''}YandexGPT",
            callback_data="service_yandexgpt"
        )
        keyboard.append([gigachat_button, yandex_button])
    else:
        keyboard.append([gigachat_button])
        if current_choice == "yandexgpt":
            user_service_choice[user_id] = "gigachat"
    
    return InlineKeyboardMarkup(keyboard)


def get_main_keyboard(user_id: int = None) -> ReplyKeyboardMarkup:
    """Создает постоянную клавиатуру внизу экрана с кнопками выбора сервиса"""
    # Получаем текущий выбор пользователя (по умолчанию GigaChat)
    if user_id is not None:
        current_choice = user_service_choice.get(user_id, "gigachat")
    else:
        current_choice = "gigachat"
    
    # Создаем кнопки с метками для выбранного сервиса
    buttons = []
    
    # GigaChat всегда доступен
    if current_choice == "gigachat":
        buttons.append(KeyboardButton("✅ GigaChat"))
    else:
        buttons.append(KeyboardButton("GigaChat"))
    
    # YandexGPT (если доступен)
    if yandex_sdk is not None:
        if current_choice == "yandexgpt":
            buttons.append(KeyboardButton("✅ YandexGPT"))
        else:
            buttons.append(KeyboardButton("YandexGPT"))
    
    # Ollama (если доступен)
    ollama_base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_enabled = os.getenv("OLLAMA_ENABLED", "true").lower() == "true"
    if ollama is not None or (ollama_enabled and ollama_base_url):
        if current_choice == "ollama":
            buttons.append(KeyboardButton("✅ Ollama"))
        else:
            buttons.append(KeyboardButton("Ollama"))
    
    # Убеждаемся, что есть хотя бы одна кнопка
    if not buttons:
        buttons.append(KeyboardButton("✅ GigaChat"))
    
    keyboard = [buttons]
    
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


# Инициализация YandexGPT (если доступен)
yandex_sdk = None
try:
    yandex_folder_id = os.getenv("YANDEX_FOLDER_ID")
    yandex_api_key = os.getenv("YANDEX_API_KEY")
    if yandex_folder_id and yandex_api_key:
        yandex_sdk = YCloudML(
            folder_id=yandex_folder_id,
            auth=yandex_api_key,
        )
        logger.log_info("YandexGPT SDK инициализирован")
        print("[OK] YandexGPT готов")
    else:
        logger.log_info("YandexGPT не настроен (YANDEX_FOLDER_ID или YANDEX_API_KEY не найдены)")
        print("[WARN] YandexGPT не настроен")
except Exception as e:
    logger.log_error(f"Ошибка инициализации YandexGPT: {str(e)}", traceback.format_exc())
    print(f"[WARN] YandexGPT не инициализирован: {e}")

# Инициализация Ollama (если доступен)
ollama = None
ollama_base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
ollama_model = os.getenv("OLLAMA_MODEL", "gemma3:1b")
ollama_enabled = os.getenv("OLLAMA_ENABLED", "true").lower() == "true"

if ollama_enabled:
    try:
        # Инициализируем Ollama даже если сервер недоступен (кнопка будет показана)
        ollama = OllamaManager(
            base_url=ollama_base_url,
            model=ollama_model,
            logger=logger
        )
        logger.log_info("Ollama менеджер инициализирован (проверка доступности будет выполнена при запуске)")
        print("[OK] Ollama менеджер инициализирован")
        print(f"[INFO] Ollama URL: {ollama_base_url}, Модель: {ollama_model}")
    except Exception as e:
        # Даже при ошибке создаем объект, чтобы кнопка отображалась
        logger.log_error(f"Ошибка инициализации Ollama: {str(e)}", traceback.format_exc())
        print(f"[WARN] Ошибка инициализации Ollama: {e}")
        print("[WARN] Кнопка Ollama будет скрыта. Проверьте настройки OLLAMA_BASE_URL и OLLAMA_MODEL")
else:
    print("[INFO] Ollama отключен (OLLAMA_ENABLED=false)")


async def start(update: Update, _context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    try:
        print(f"[DEBUG] Получена команда /start")
        user = update.effective_user
        if not user:
            print("[ERROR] Не удалось получить пользователя из update")
            logger.log_error("Не удалось получить пользователя из update в /start")
            return
        
        print(f"[DEBUG] Пользователь: {user.id}, имя: {user.first_name}")
        welcome = f"Привет, {user.first_name}! Я твой персональный помощник. Задай мне любой вопрос."
        
        # Получаем текущий выбор пользователя (по умолчанию GigaChat)
        current_choice = user_service_choice.get(user.id, "gigachat")
        service_map = {
            "gigachat": "GigaChat",
            "yandexgpt": "YandexGPT",
            "ollama": "Ollama"
        }
        service_info = service_map.get(current_choice, "GigaChat")
        
        # Создаем постоянную клавиатуру внизу экрана с кнопками выбора сервиса
        main_keyboard = get_main_keyboard(user.id)
        print(f"[DEBUG] Клавиатура создана")
        
        welcome_with_service = f"{welcome}\n\n🤖 Текущий сервис: {service_info}\n\n💡 Используйте кнопки внизу экрана для смены сервиса"
        
        # Отправляем сообщение только с постоянной клавиатурой
        print(f"[DEBUG] Отправка сообщения...")
        print(f"[DEBUG] Клавиатура: {main_keyboard}")
        try:
            await update.message.reply_text(
                welcome_with_service,
                reply_markup=main_keyboard
            )
            print(f"[DEBUG] Сообщение отправлено успешно")
        except Exception as send_error:
            print(f"[ERROR] Ошибка при отправке сообщения: {send_error}")
            logger.log_error(f"Ошибка при отправке сообщения в /start: {send_error}", traceback.format_exc())
            # Пробуем отправить без клавиатуры
            try:
                await update.message.reply_text(welcome_with_service)
            except:
                pass
        
        logger.log_info(f"Команда /start от пользователя {user.id}, выбран: {service_info}")
        logger.log_message(user.id, user.username or "Unknown", "/start", "IN")
        logger.log_message(user.id, user.username or "Unknown", welcome_with_service, "OUT")
        print(f"[OK] /start от {user.id}, сервис: {service_info}")
        
    except Exception as e:
        error_traceback = traceback.format_exc()
        logger.log_error(f"Ошибка в /start: {e}", error_traceback)
        print(f"[ERROR] Ошибка в /start: {e}")
        print(f"[ERROR] Traceback: {error_traceback}")


async def settings(update: Update, _context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /settings - показывает текущий сервис и обновляет клавиатуру"""
    try:
        user = update.effective_user
        current_choice = user_service_choice.get(user.id, "gigachat")
        service_map = {
            "gigachat": "GigaChat",
            "yandexgpt": "YandexGPT",
            "ollama": "Ollama"
        }
        service_info = service_map.get(current_choice, "GigaChat")
        
        main_keyboard = get_main_keyboard(user.id)
        
        message = f"⚙️ Настройки сервиса\n\n🤖 Текущий сервис: {service_info}\n\n💡 Используйте кнопки внизу экрана для смены сервиса"
        
        await update.message.reply_text(message, reply_markup=main_keyboard)
        
        logger.log_info(f"Команда /settings от пользователя {user.id}")
        print(f"[OK] /settings от {user.id}")
        
    except Exception as e:
        logger.log_error(f"Ошибка в /settings: {e}", traceback.format_exc())
        print(f"[ERROR] Ошибка в /settings: {e}")


async def service_callback(update: Update, _context: ContextTypes.DEFAULT_TYPE):
    """Обработчик callback для выбора сервиса"""
    try:
        query = update.callback_query
        await query.answer()
        
        user = query.from_user
        service = query.data.replace("service_", "")
        
        # Сохраняем выбор пользователя
        user_service_choice[user.id] = service
        service_map = {
            "gigachat": "GigaChat",
            "yandexgpt": "YandexGPT",
            "ollama": "Ollama"
        }
        service_name = service_map.get(service, "GigaChat")
        
        logger.log_info(f"Пользователь {user.id} выбрал сервис: {service_name}")
        print(f"[OK] Пользователь {user.id} выбрал: {service_name}")
        
        # Обновляем постоянную клавиатуру внизу экрана
        updated_main_keyboard = get_main_keyboard(user.id)
        
        # Обновляем сообщение
        message = f"✅ Сервис изменен на: {service_name}\n\nТеперь все запросы будут обрабатываться через {service_name}."
        
        try:
            await query.edit_message_text(message)
        except:
            pass
        
        # Отправляем сообщение с обновленной постоянной клавиатурой
        try:
            await query.message.reply_text(
                message,
                reply_markup=updated_main_keyboard
            )
        except:
            pass
        
    except Exception as e:
        logger.log_error(f"Ошибка в service_callback: {e}", traceback.format_exc())
        print(f"[ERROR] Ошибка в service_callback: {e}")


async def handle_message(update: Update, _context: ContextTypes.DEFAULT_TYPE):
    """Обработчик текстовых сообщений"""
    try:
        print(f"[DEBUG] Получено сообщение")
        user = update.effective_user
        if not user:
            print("[ERROR] Не удалось получить пользователя из update")
            logger.log_error("Не удалось получить пользователя из update")
            return
            
        user_message = update.message.text
        if not user_message:
            print("[WARN] Пустое сообщение")
            return
        
        print(f"[DEBUG] Сообщение от {user.id}: {user_message[:50]}")
        
        # Обработка кнопок выбора сервиса в постоянной клавиатуре
        user_message_clean = user_message.strip()
        
        if user_message_clean in ["GigaChat", "✅ GigaChat"]:
            user_service_choice[user.id] = "gigachat"
            service_name = "GigaChat"
            logger.log_info(f"Пользователь {user.id} выбрал сервис: {service_name} (через постоянную клавиатуру)")
            print(f"[OK] Пользователь {user.id} выбрал: {service_name}")
            
            # Обновляем клавиатуру
            updated_keyboard = get_main_keyboard(user.id)
            await update.message.reply_text(
                f"✅ Сервис изменен на: {service_name}\n\nТеперь все запросы будут обрабатываться через {service_name}.",
                reply_markup=updated_keyboard
            )
            return
        
        elif user_message_clean in ["YandexGPT", "✅ YandexGPT"]:
            if yandex_sdk is None:
                await update.message.reply_text(
                    "❌ YandexGPT недоступен. Проверьте настройки YANDEX_FOLDER_ID и YANDEX_API_KEY в .env",
                    reply_markup=get_main_keyboard(user.id)
                )
                return
            
            user_service_choice[user.id] = "yandexgpt"
            service_name = "YandexGPT"
            logger.log_info(f"Пользователь {user.id} выбрал сервис: {service_name} (через постоянную клавиатуру)")
            print(f"[OK] Пользователь {user.id} выбрал: {service_name}")
            
            # Обновляем клавиатуру
            updated_keyboard = get_main_keyboard(user.id)
            await update.message.reply_text(
                f"✅ Сервис изменен на: {service_name}\n\nТеперь все запросы будут обрабатываться через {service_name}.",
                reply_markup=updated_keyboard
            )
            return
        
        elif user_message_clean in ["Ollama", "✅ Ollama"]:
            if ollama is None:
                await update.message.reply_text(
                    "❌ Ollama недоступен. Проверьте настройки OLLAMA_BASE_URL в .env и убедитесь, что Ollama запущен.",
                    reply_markup=get_main_keyboard(user.id)
                )
                return
            
            user_service_choice[user.id] = "ollama"
            service_name = "Ollama"
            logger.log_info(f"Пользователь {user.id} выбрал сервис: {service_name} (через постоянную клавиатуру)")
            print(f"[OK] Пользователь {user.id} выбрал: {service_name}")
            
            # Обновляем клавиатуру
            updated_keyboard = get_main_keyboard(user.id)
            await update.message.reply_text(
                f"✅ Сервис изменен на: {service_name}\n\nТеперь все запросы будут обрабатываться через {service_name}.",
                reply_markup=updated_keyboard
            )
            return
        
        
        print(f"[MSG] Сообщение от {user.id} ({user.username or 'Unknown'}): {user_message[:50]}")
        logger.log_info(f"Сообщение от {user.id}: {user_message[:50]}")
        logger.log_message(user.id, user.username or "Unknown", user_message, "IN")
        
        # Получаем выбранный сервис (по умолчанию GigaChat)
        service = user_service_choice.get(user.id, "gigachat")
        service_map = {
            "gigachat": "GigaChat",
            "yandexgpt": "YandexGPT",
            "ollama": "Ollama"
        }
        service_name = service_map.get(service, "GigaChat")
        
        print(f"[SERVICE] Используется сервис: {service_name}")
        
        # Отправляем "Думаю..."
        thinking_msg = await update.message.reply_text("Думаю...")
        
        bot_response = None
        
        if service == "gigachat":
            # Используем GigaChat
            if giga is None:
                bot_response = "Извините, GigaChat не настроен. Проверьте GIGACHAT_CREDENTIALS в файле .env"
                await thinking_msg.delete()
                await update.message.reply_text(bot_response)
                logger.log_error("Попытка использовать GigaChat, но он не инициализирован")
                return
            
            # Формируем запрос к GigaChat
            messages = [
                {"role": "system", "content": SYSTEM_MESSAGE},
                {"role": "user", "content": user_message}
            ]
            payload = {"messages": messages}
            
            logger.log_gigachat_request(user_message, SYSTEM_MESSAGE)
            print("[GIGACHAT] Запрос к GigaChat...")
            
            try:
                response = await asyncio.to_thread(giga.chat, payload)
                print(f"[DEBUG] Ответ получен, тип: {type(response)}")
            except Exception as e:
                error_msg = f"Ошибка при запросе к GigaChat: {str(e)}"
                logger.log_error(error_msg, traceback.format_exc())
                print(f"[ERROR] {error_msg}")
                bot_response = "Извините, произошла ошибка при обращении к GigaChat. Попробуйте еще раз."
                await thinking_msg.delete()
                await update.message.reply_text(bot_response)
                return
            
            # Извлекаем ответ от GigaChat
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
                    bot_response = "Извините, не удалось получить ответ."
            except Exception as e:
                error_msg = f"Ошибка при обработке ответа GigaChat: {str(e)}"
                logger.log_error(error_msg, traceback.format_exc())
                bot_response = "Извините, произошла ошибка при обработке ответа."
            
            logger.log_gigachat_response(bot_response)
            
        elif service == "ollama":
            # Используем Ollama
            if ollama is None:
                bot_response = "Извините, Ollama не настроен. Проверьте OLLAMA_BASE_URL в файле .env и убедитесь, что Ollama запущен."
                await thinking_msg.delete()
                await update.message.reply_text(bot_response)
                logger.log_error("Попытка использовать Ollama, но он не инициализирован")
                return
            
            print("[OLLAMA] Запрос к Ollama...")
            logger.log_info(f"Ollama запрос | Системное сообщение: {SYSTEM_MESSAGE} | Пользователь: {user_message}")
            
            try:
                bot_response = await ollama.chat(
                    user_message=user_message,
                    system_message=SYSTEM_MESSAGE
                )
                print(f"[DEBUG] Ответ получен от Ollama")
            except Exception as e:
                error_msg = f"Ошибка при запросе к Ollama: {str(e)}"
                logger.log_error(error_msg, traceback.format_exc())
                print(f"[ERROR] {error_msg}")
                bot_response = "Извините, произошла ошибка при обращении к Ollama. Убедитесь, что Ollama запущен и доступен."
                await thinking_msg.delete()
                await update.message.reply_text(bot_response)
                return
            
            logger.log_info(f"Ollama ответ: {bot_response[:200]}...")
            
        elif service == "yandexgpt":
            # Используем YandexGPT
            if yandex_sdk is None:
                bot_response = "Извините, YandexGPT не настроен. Проверьте YANDEX_FOLDER_ID и YANDEX_API_KEY в файле .env"
                await thinking_msg.delete()
                await update.message.reply_text(bot_response)
                logger.log_error("Попытка использовать YandexGPT, но он не инициализирован")
                return
            
            # Формируем запрос к YandexGPT
            messages = [
                {"role": "system", "text": SYSTEM_MESSAGE},
                {"role": "user", "text": user_message}
            ]
            
            print("[YANDEXGPT] Запрос к YandexGPT...")
            logger.log_info(f"YandexGPT запрос | Системное сообщение: {SYSTEM_MESSAGE} | Пользователь: {user_message}")
            
            try:
                model = yandex_sdk.models.completions("yandexgpt")
                operation = model.run_deferred(messages)
                response = operation.wait()
                print(f"[DEBUG] Ответ получен, тип: {type(response)}")
            except Exception as e:
                error_msg = f"Ошибка при запросе к YandexGPT: {str(e)}"
                logger.log_error(error_msg, traceback.format_exc())
                print(f"[ERROR] {error_msg}")
                bot_response = "Извините, произошла ошибка при обращении к YandexGPT. Попробуйте еще раз."
                await thinking_msg.delete()
                await update.message.reply_text(bot_response)
                return
            
            # Извлекаем ответ от YandexGPT
            try:
                if hasattr(response, 'alternatives') and len(response.alternatives) > 0:
                    bot_response = response.alternatives[0].text
                elif hasattr(response, 'text'):
                    bot_response = response.text
                elif isinstance(response, str):
                    bot_response = response
                else:
                    error_details = f"Тип: {type(response)}, Атрибуты: {dir(response)[:10]}"
                    logger.log_error("Неожиданная структура ответа YandexGPT", error_details)
                    bot_response = "Извините, не удалось получить ответ."
            except Exception as e:
                error_msg = f"Ошибка при обработке ответа YandexGPT: {str(e)}"
                logger.log_error(error_msg, traceback.format_exc())
                bot_response = "Извините, произошла ошибка при обработке ответа."
            
            logger.log_info(f"YandexGPT ответ: {bot_response[:200]}...")
        
        if not bot_response:
            bot_response = "Извините, не удалось получить ответ."
        
        print(f"[OK] Ответ получен от {service_name}: {bot_response[:30]}...")
        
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
        print("[INFO] SSL патч применен для httpx")
        
        # Создаем приложение Telegram с настройками для обхода SSL проблем
        try:
            application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
        except Exception as e:
            print(f"[ERROR] Ошибка при создании приложения: {e}")
            raise
        print("[OK] Приложение создано")
        
        # Регистрируем обработчики
        application.add_handler(CommandHandler("start", start))
        application.add_handler(CommandHandler("settings", settings))
        application.add_handler(CallbackQueryHandler(service_callback, pattern="^service_"))
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
        application.add_error_handler(error_handler)
        print("[OK] Обработчики зарегистрированы")
        
        # Настраиваем автоматическое обновление токена GigaChat после инициализации
        async def post_init(_application: Application):
            """Функция, вызываемая после инициализации приложения"""
            if giga is not None:
                await giga.start_auto_refresh()
            # Проверяем доступность Ollama
            if ollama is not None:
                is_available = await ollama.check_availability()
                if is_available:
                    logger.log_info("Ollama доступен и готов к работе")
                    print("[OK] Ollama доступен")
                else:
                    logger.log_warning("Ollama недоступен. Убедитесь, что Ollama запущен.")
                    print("[WARN] Ollama недоступен")
        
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
            # Закрываем Ollama клиент
            if ollama is not None:
                try:
                    loop = asyncio.get_event_loop()
                    if loop.is_running():
                        asyncio.create_task(ollama.close())
                    else:
                        loop.run_until_complete(ollama.close())
                except:
                    pass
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
