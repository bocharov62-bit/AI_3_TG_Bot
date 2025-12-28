# Оптимизация Docker образа

## ✅ Что было оптимизировано

### 1. Безопасность
- ✅ Контейнер запускается от непривилегированного пользователя `botuser`
- ✅ Минимальные права доступа
- ✅ Файлы `.env` не попадают в образ

### 2. Размер образа
- ✅ Используется `python:3.11-slim` (минимальный размер)
- ✅ `--no-cache-dir` для pip (меньше размер)
- ✅ `.dockerignore` исключает ненужные файлы
- ✅ Копируются только необходимые файлы

### 3. Производительность
- ✅ Многоступенчатая установка зависимостей
- ✅ Оптимизация слоев Docker
- ✅ Кэширование зависимостей

### 4. Поддержка
- ✅ Метаданные образа (LABEL)
- ✅ Healthcheck в docker-compose
- ✅ Автоматический перезапуск

## 📊 Сравнение размеров

- **Базовый образ:** python:3.11-slim (~45 MB)
- **С зависимостями:** ~200-300 MB (примерно)
- **С кодом:** ~200-300 MB (код занимает мало места)

## 🔧 Рекомендации для production

1. Используйте конкретные версии тегов:
   ```dockerfile
   FROM python:3.11-slim
   # Лучше: FROM python:3.11.10-slim
   ```

2. Регулярно обновляйте зависимости:
   ```bash
   docker-compose build --no-cache
   ```

3. Используйте multi-stage build для дальнейшей оптимизации (опционально):
   ```dockerfile
   FROM python:3.11-slim as builder
   WORKDIR /app
   COPY requirements.txt .
   RUN pip install --user -r requirements.txt
   
   FROM python:3.11-slim
   COPY --from=builder /root/.local /root/.local
   # ... остальное
   ```

4. Настройте лимиты ресурсов в docker-compose.yml:
   ```yaml
   deploy:
     resources:
       limits:
         cpus: '1.0'
         memory: 512M
   ```

