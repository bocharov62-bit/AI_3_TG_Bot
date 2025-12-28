# Инструкция по развертыванию на GitHub

## 📋 Подготовка к публикации

### 1. Проверка файлов

Убедитесь, что:
- ✅ Файл `.env` в `.gitignore` (уже есть)
- ✅ Файл `.env.example` создан (шаблон для других пользователей)
- ✅ Все токены и секреты не закоммичены
- ✅ `Dockerfile` и `docker-compose.yml` настроены

### 2. Инициализация Git репозитория

```bash
# Инициализация
git init

# Добавление файлов
git add .

# Первый коммит
git commit -m "Initial commit: Telegram AI Bot v1.0.0"

# Добавление remote (замените на свой URL)
git remote add origin https://github.com/ваш_username/ваш_репозиторий.git

# Отправка на GitHub
git branch -M main
git push -u origin main
```

## 🔒 Безопасность

### Важные правила:

1. **НИКОГДА не коммитьте:**
   - `.env` файл
   - Токены и ключи
   - Сертификаты (если они секретные)
   - Логи с личной информацией

2. **МОЖНО коммитить:**
   - `.env.example` (шаблон без реальных значений)
   - Код
   - Документацию
   - Docker файлы

### Проверка перед коммитом:

```bash
# Проверить, что .env не в индексе
git status | grep .env

# Проверить, что нет секретов в коде
git diff --cached | grep -i "token\|password\|secret\|key"
```

## 📦 Публикация Docker образа

### На Docker Hub

1. Создайте аккаунт на [Docker Hub](https://hub.docker.com/)
2. Залогиньтесь: `docker login`
3. Соберите образ с тегом: `docker build -t ваш_username/telegram-ai-bot:latest .`
4. Загрузите: `docker push ваш_username/telegram-ai-bot:latest`

### На GitHub Container Registry

1. Создайте Personal Access Token на GitHub
2. Залогиньтесь: `docker login ghcr.io`
3. Соберите образ: `docker build -t ghcr.io/ваш_username/telegram-ai-bot:latest .`
4. Загрузите: `docker push ghcr.io/ваш_username/telegram-ai-bot:latest`

## 🚀 Развертывание на сервере

### Через GitHub

1. Клонируйте репозиторий на сервер:
   ```bash
   git clone https://github.com/ваш_username/ваш_репозиторий.git
   cd ваш_репозиторий
   ```

2. Создайте файл `.env`:
   ```bash
   cp .env.example .env
   nano .env  # или другой редактор
   ```

3. Запустите через Docker Compose:
   ```bash
   docker-compose up -d
   ```

### Автоматическое развертывание (опционально)

Можно настроить GitHub Actions для автоматической сборки и развертывания.

## 📝 Что нужно указать в README на GitHub

1. Описание проекта
2. Требования
3. Инструкции по установке
4. Пример `.env.example`
5. Инструкции по запуску
6. Информацию о Docker

Все это уже есть в нашем `README.md`!

## ⚠️ Важные замечания

- Не публикуйте приватные ключи и токены
- Используйте GitHub Secrets для CI/CD
- Регулярно обновляйте зависимости
- Следите за безопасностью

