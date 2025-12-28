# Скрипт запуска бота для PowerShell
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "ЗАПУСК TELEGRAM БОТА" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Проверяем версию Python 3.12 (совместим с gigachat)
$pythonVersion = py -3.12 --version 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host "Python найден: $pythonVersion" -ForegroundColor Green
    Write-Host ""
    Write-Host "Запуск бота с Python 3.12..." -ForegroundColor Yellow
    Write-Host ""
    py -3.12 bot.py
} else {
    Write-Host "ОШИБКА: Python не найден!" -ForegroundColor Red
    Write-Host "Установите Python с https://www.python.org/" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Нажмите любую клавишу для выхода..."
    $null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
}

