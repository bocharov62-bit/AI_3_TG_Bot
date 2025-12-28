@echo off
chcp 65001 >nul
echo ========================================
echo УСТАНОВКА ЗАВИСИМОСТЕЙ ПРОЕКТА
echo ========================================
echo.

echo Используется Python 3.12 (совместим с gigachat и Pydantic V1)
echo.

echo Шаг 1: Обновление pip, setuptools и wheel...
py -3.12 -m pip install --upgrade pip setuptools wheel
if %errorlevel% neq 0 (
    py -3.12 -m pip install --upgrade pip setuptools wheel
)
echo.

echo Шаг 2: Установка основных зависимостей...
echo Установка python-telegram-bot...
py -3.12 -m pip install python-telegram-bot
if %errorlevel% neq 0 (
    py -3.12 -m pip install python-telegram-bot
)
echo.

echo Установка python-dotenv...
py -3.12 -m pip install python-dotenv
if %errorlevel% neq 0 (
    py -3.12 -m pip install python-dotenv
)
echo.

echo Установка httpx...
py -3.12 -m pip install httpx
if %errorlevel% neq 0 (
    py -3.12 -m pip install httpx
)
echo.

echo Шаг 3: Установка gigachat (может потребоваться время)...
py -3.12 -m pip install gigachat
if %errorlevel% neq 0 (
    py -3.12 -m pip install gigachat
)
echo.

echo Шаг 4: Установка yandex-cloud-ml-sdk...
py -3.12 -m pip install yandex-cloud-ml-sdk
if %errorlevel% neq 0 (
    py -3.12 -m pip install yandex-cloud-ml-sdk
)
echo.

echo ========================================
echo ПРОВЕРКА УСТАНОВКИ
echo ========================================
py -3.12 -c "import telegram; print('[OK] python-telegram-bot установлен')"
py -3.12 -c "import dotenv; print('[OK] python-dotenv установлен')"
py -3.12 -c "import httpx; print('[OK] httpx установлен')"
py -3.12 -c "import gigachat; print('[OK] gigachat установлен')" 2>nul || echo "[WARN] gigachat может быть не установлен полностью"
py -3.12 -c "import yandex_cloud_ml_sdk; print('[OK] yandex-cloud-ml-sdk установлен')" 2>nul || echo "[WARN] yandex-cloud-ml-sdk может быть не установлен"

echo.
echo ========================================
echo УСТАНОВКА ЗАВЕРШЕНА
echo ========================================
echo.
echo Если возникли ошибки с grpcio-tools, это нормально.
echo Основные пакеты (python-telegram-bot) должны быть установлены.
echo.
pause

