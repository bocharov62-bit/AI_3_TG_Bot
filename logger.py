import logging
from datetime import datetime
from pathlib import Path


class BotLogger:
    """Класс для логирования работы бота в TXT файл"""
    
    def __init__(self, log_file="bot_log.txt"):
        """
        Инициализация логгера
        
        Args:
            log_file: Имя файла для логирования
        """
        self.log_file = Path(log_file)
        self.logger = logging.getLogger("TelegramBot")
        self.logger.setLevel(logging.INFO)
        
        # Удаляем существующие обработчики
        self.logger.handlers = []
        
        # Создаем обработчик для записи в файл
        file_handler = logging.FileHandler(
            self.log_file, 
            encoding='utf-8',
            mode='a'  # Режим добавления
        )
        file_handler.setLevel(logging.INFO)
        
        # Формат логов: дата/время | уровень | сообщение
        formatter = logging.Formatter(
            '%(asctime)s | %(levelname)s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(formatter)
        
        self.logger.addHandler(file_handler)
    
    def log_message(self, user_id: int, username: str, message_text: str, direction: str):
        """
        Логирование сообщения пользователя или бота
        
        Args:
            user_id: ID пользователя
            username: Имя пользователя
            message_text: Текст сообщения
            direction: 'IN' для входящих, 'OUT' для исходящих
        """
        direction_text = "ВХОДЯЩЕЕ" if direction == "IN" else "ИСХОДЯЩЕЕ"
        log_msg = f"[{direction_text}] User ID: {user_id} | Username: {username} | Message: {message_text}"
        self.logger.info(log_msg)
    
    def log_error(self, error_message: str, error_details: str = ""):
        """
        Логирование ошибок
        
        Args:
            error_message: Сообщение об ошибке
            error_details: Дополнительные детали ошибки
        """
        log_msg = f"ОШИБКА: {error_message}"
        if error_details:
            log_msg += f" | Детали: {error_details}"
        self.logger.error(log_msg)
    
    def log_info(self, message: str):
        """
        Логирование информационных сообщений
        
        Args:
            message: Информационное сообщение
        """
        self.logger.info(f"INFO: {message}")
    
    def log_gigachat_request(self, user_message: str, system_message: str):
        """
        Логирование запроса к GigaChat
        
        Args:
            user_message: Сообщение пользователя
            system_message: Системное сообщение
        """
        self.logger.info(f"GigaChat запрос | Системное сообщение: {system_message} | Пользователь: {user_message}")
    
    def log_gigachat_response(self, response: str):
        """
        Логирование ответа от GigaChat
        
        Args:
            response: Ответ от GigaChat
        """
        self.logger.info(f"GigaChat ответ: {response[:200]}...")  # Первые 200 символов








