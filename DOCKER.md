# Docker инструкции

## 🐳 Быстрый старт

### Требования
- Docker и Docker Compose установлены
- Файл `.env` создан (см. `.env.example`)

### Запуск

```bash
# Сборка и запуск
docker-compose up -d

# Просмотр логов
docker-compose logs -f telegram-bot

# Остановка
docker-compose down
```

## 📦 Сборка образа

### Базовая сборка

```bash
docker build -t telegram-ai-bot:latest .
```

### С тегом версии

```bash
docker build -t telegram-ai-bot:1.0.0 .
docker tag telegram-ai-bot:1.0.0 telegram-ai-bot:latest
```

## 🚀 Запуск контейнера

### С docker-compose (рекомендуется)

```bash
docker-compose up -d
```

### Вручную

```bash
docker run -d \
  --name telegram-ai-bot \
  --env-file .env \
  --restart unless-stopped \
  -v $(pwd)/bot_log.txt:/app/bot_log.txt \
  -v $(pwd)/logs:/app/logs \
  telegram-ai-bot:latest
```

## 📝 Переменные окружения

Все переменные окружения загружаются из файла `.env`. См. `.env.example` для примера.

**Важно:** Файл `.env` должен содержать:
- `TELEGRAM_BOT_TOKEN` (обязательно)
- `GIGACHAT_CREDENTIALS` (обязательно)
- Другие переменные (опционально)

## 🔧 Конфигурация

### Ollama на хосте

Если Ollama запущен на хосте, контейнер автоматически подключается через `host.docker.internal`.

Для Linux может потребоваться изменить `docker-compose.yml`:
```yaml
network_mode: host
```

### Ollama в Docker

Раскомментируйте секцию `ollama` в `docker-compose.yml`:

```yaml
services:
  ollama:
    image: ollama/ollama:latest
    container_name: ollama
    restart: unless-stopped
    volumes:
      - ollama_data:/root/.ollama
    ports:
      - "11434:11434"
```

И добавьте зависимость:
```yaml
depends_on:
  - ollama
```

## 📊 Мониторинг

### Просмотр логов

```bash
# Все логи
docker-compose logs telegram-bot

# Последние 100 строк
docker-compose logs --tail=100 telegram-bot

# Следить за логами
docker-compose logs -f telegram-bot
```

### Проверка статуса

```bash
docker-compose ps
docker ps | grep telegram-ai-bot
```

### Статистика ресурсов

```bash
docker stats telegram-ai-bot
```

## 🔄 Обновление

```bash
# Остановить текущий контейнер
docker-compose down

# Пересобрать образ
docker-compose build --no-cache

# Запустить снова
docker-compose up -d
```

## 🐛 Отладка

### Вход в контейнер

```bash
docker exec -it telegram-ai-bot /bin/bash
```

### Проверка файлов

```bash
# Проверить переменные окружения
docker exec telegram-ai-bot env | grep -E 'TELEGRAM|GIGACHAT|YANDEX|OLLAMA'

# Проверить логи
docker exec telegram-ai-bot cat /app/bot_log.txt | tail -50
```

### Пересоздание контейнера

```bash
docker-compose down
docker-compose up -d --force-recreate
```

## 🗑️ Очистка

### Удаление контейнера и образа

```bash
docker-compose down
docker rmi telegram-ai-bot
```

### Полная очистка (осторожно!)

```bash
docker-compose down -v
docker system prune -a
```

## 🔒 Безопасность

- ✅ Контейнер запускается от непривилегированного пользователя
- ✅ Минимальный базовый образ (python:3.11-slim)
- ✅ Файл `.env` не попадает в образ (только через volumes)
- ✅ Сертификаты монтируются как read-only

## 📦 Оптимизация размера образа

Текущая конфигурация уже оптимизирована:
- Используется `python:3.11-slim` (минимальный размер)
- `--no-cache-dir` для pip
- `.dockerignore` исключает ненужные файлы
- Только необходимые файлы копируются в образ

## 🌐 Развертывание на сервере

### Production рекомендации

1. Используйте Docker Compose для управления
2. Настройте автоматический перезапуск (`restart: unless-stopped`)
3. Настройте логирование (можно использовать Docker logging drivers)
4. Используйте секреты Docker или внешний менеджер секретов
5. Регулярно обновляйте базовый образ

### Пример с Docker Swarm (для кластера)

```yaml
version: '3.8'
services:
  telegram-bot:
    image: telegram-ai-bot:latest
    deploy:
      replicas: 1
      restart_policy:
        condition: on-failure
    secrets:
      - telegram_token
      - gigachat_credentials
    environment:
      - TELEGRAM_BOT_TOKEN_FILE=/run/secrets/telegram_token
      - GIGACHAT_CREDENTIALS_FILE=/run/secrets/gigachat_credentials
```

## 📚 Дополнительные ресурсы

- [Docker Documentation](https://docs.docker.com/)
- [Docker Compose Documentation](https://docs.docker.com/compose/)
- [Python Docker Best Practices](https://docs.docker.com/language/python/)

