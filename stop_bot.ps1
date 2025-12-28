# Скрипт для остановки Python ботов, использующих Ollama

Write-Host "Поиск процессов Python, которые могут быть ботами..." -ForegroundColor Yellow

# Получаем все процессы Python
$pythonProcesses = Get-Process python* -ErrorAction SilentlyContinue

if ($pythonProcesses) {
    foreach ($proc in $pythonProcesses) {
        try {
            $cmdLine = (Get-WmiObject Win32_Process -Filter "ProcessId = $($proc.Id)").CommandLine
            
            # Пропускаем pylint и другие системные процессы
            if ($cmdLine -and $cmdLine -notlike "*pylint*" -and $cmdLine -notlike "*lsp_server*") {
                Write-Host "`nНайден процесс:" -ForegroundColor Cyan
                Write-Host "  PID: $($proc.Id)" -ForegroundColor White
                Write-Host "  Команда: $cmdLine" -ForegroundColor Gray
                
                $answer = Read-Host "Остановить этот процесс? (y/n)"
                if ($answer -eq "y" -or $answer -eq "Y") {
                    Stop-Process -Id $proc.Id -Force
                    Write-Host "  Процесс $($proc.Id) остановлен" -ForegroundColor Green
                }
            }
        } catch {
            Write-Host "  Не удалось получить информацию о процессе $($proc.Id)" -ForegroundColor Red
        }
    }
} else {
    Write-Host "Процессы Python не найдены" -ForegroundColor Green
}

Write-Host "`nГотово!" -ForegroundColor Green

