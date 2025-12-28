@echo off
chcp 65001 >nul
echo ========================================
echo УСТАНОВКА МИНИМАЛЬНЫХ ЗАВИСИМОСТЕЙ
echo ========================================
echo.
echo Этот скрипт установит только критичные пакеты для работы бота.
echo.
echo Используется Python 3.12 (совместим с gigachat и Pydantic V1)
echo.

echo Шаг 1: Обновление pip...
py -3.12 -m pip install --upgrade pip
if %errorlevel% neq 0 py -3.12 -m pip install --upgrade pip
echo.

echo Шаг 2: Установка python-telegram-bot (основной пакет)...
py -3.12 -m pip install python-telegram-bot
if %errorlevel% neq 0 py -3.12 -m pip install python-telegram-bot
echo.

echo Шаг 3: Установка python-dotenv...
py -3.12 -m pip install python-dotenv
if %errorlevel% neq 0 py -3.12 -m pip install python-dotenv
echo.

echo Шаг 4: Установка httpx...
py -3.12 -m pip install httpx
if %errorlevel% neq 0 py -3.12 -m pip install httpx
echo.

echo ========================================
echo ПРОВЕРКА УСТАНОВКИ
echo ========================================
py -3.12 -c "import telegram; print('[OK] python-telegram-bot установлен')" 2>nul || echo "[ERROR] python-telegram-bot НЕ установлен"
py -3.12 -c "import dotenv; print('[OK] python-dotenv установлен')" 2>nul || echo "[ERROR] python-dotenv НЕ установлен"
py -3.12 -c "import httpx; print('[OK] httpx установлен')" 2>nul || echo "[ERROR] httpx НЕ установлен"

echo.
echo ========================================
echo ЗАМЕЧАНИЕ
echo ========================================
echo Пакеты gigachat и yandex-cloud-ml-sdk не установлены.
echo Бот будет работать, но функции GigaChat/YandexGPT могут быть недоступны.
echo Для их установки запустите install_dependencies.bat
echo (потребуется Microsoft Visual C++ Build Tools).
echo.
pause

