# Используем официальный образ Python 3.11 slim (минимальный размер)
FROM python:3.11-slim

# Устанавливаем метаданные образа
LABEL maintainer="Your Name <your.email@example.com>"
LABEL description="Telegram AI Bot with GigaChat, YandexGPT and Ollama integration"
LABEL version="1.0.0"

# Устанавливаем переменные окружения
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Создаем непривилегированного пользователя для безопасности
RUN groupadd -r botuser && useradd -r -g botuser botuser

# Устанавливаем рабочую директорию
WORKDIR /app

# Копируем файл зависимостей
COPY requirements.txt .

# Устанавливаем зависимости
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Копируем только необходимые файлы проекта
# Основные модули
COPY bot.py logger.py ollama_manager.py gigachat_manager.py ./

# Создаем директории для логов с правильными правами
RUN mkdir -p /app/logs && \
    chown -R botuser:botuser /app

# Переключаемся на непривилегированного пользователя
USER botuser

# Команда запуска бота
CMD ["python", "bot.py"]

