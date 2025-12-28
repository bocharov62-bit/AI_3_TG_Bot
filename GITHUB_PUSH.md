# Инструкция по отправке на GitHub

## ✅ Проверка безопасности выполнена

- ✅ `.env` файл НЕ будет закоммичен (в .gitignore)
- ✅ `bot_log.txt` НЕ будет закоммичен (в .gitignore)
- ✅ В коде нет хардкода токенов
- ✅ `.env.example` безопасен (шаблон)

## 📤 Отправка на GitHub

### 1. Добавьте remote репозиторий

```bash
# Замените на ваш репозиторий
git remote add origin https://github.com/bocharov62-bit/__AI_Bot.git

# Или если репозиторий уже существует
git remote set-url origin https://github.com/bocharov62-bit/__AI_Bot.git
```

### 2. Переименуйте ветку в main (если нужно)

```bash
git branch -M main
```

### 3. Отправьте код на GitHub

```bash
git push -u origin main
```

Если будет запрошен пароль, используйте:
- Personal Access Token (рекомендуется)
- Или настройте SSH ключи

### 4. Проверка после отправки

После отправки проверьте на GitHub:
- ✅ Файл `.env` отсутствует в репозитории
- ✅ Файл `bot_log.txt` отсутствует
- ✅ Все файлы загружены корректно
- ✅ `.env.example` присутствует

---

## ⚠️ Если случайно закоммитили .env

Если по ошибке закоммитили `.env`:

1. **Немедленно отзовите токены** в соответствующих сервисах
2. **Сгенерируйте новые токены**
3. **Удалите .env из истории Git** (осторожно!):
   ```bash
   git filter-branch --force --index-filter "git rm --cached --ignore-unmatch .env" --prune-empty --tag-name-filter cat -- --all
   git push origin --force --all
   ```

---

**Готово к публикации!** 🚀

