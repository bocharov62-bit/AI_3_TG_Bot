#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Скрипт для поиска и остановки Python ботов, использующих Ollama
"""

import psutil
import sys

def find_bot_processes():
    """Находит все процессы Python, которые могут быть ботами"""
    bot_processes = []
    
    for proc in psutil.process_iter(['pid', 'name', 'cmdline', 'cwd']):
        try:
            if proc.info['name'] and 'python' in proc.info['name'].lower():
                cmdline = ' '.join(proc.info['cmdline']) if proc.info['cmdline'] else ''
                
                # Пропускаем системные процессы
                if any(skip in cmdline.lower() for skip in ['pylint', 'lsp_server', 'pip', 'setuptools']):
                    continue
                
                # Ищем процессы, которые могут быть ботами
                if any(keyword in cmdline.lower() for keyword in ['bot.py', 'telegram', 'ollama', 'gigachat']):
                    bot_processes.append({
                        'pid': proc.info['pid'],
                        'name': proc.info['name'],
                        'cmdline': cmdline,
                        'cwd': proc.info['cwd']
                    })
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass
    
    return bot_processes

def main():
    print("Поиск процессов Python ботов...\n")
    
    processes = find_bot_processes()
    
    if not processes:
        print("Боты не найдены. Все процессы Python, использующие Ollama, уже остановлены.")
        return
    
    print(f"Найдено процессов: {len(processes)}\n")
    
    for i, proc in enumerate(processes, 1):
        print(f"{i}. PID: {proc['pid']}")
        print(f"   Команда: {proc['cmdline'][:100]}...")
        print(f"   Рабочая директория: {proc['cwd']}")
        print()
    
    if len(processes) == 1:
        answer = input(f"Остановить процесс {processes[0]['pid']}? (y/n): ")
        if answer.lower() == 'y':
            try:
                p = psutil.Process(processes[0]['pid'])
            p.terminate()
                print(f"Процесс {processes[0]['pid']} остановлен.")
            except Exception as e:
                print(f"Ошибка при остановке процесса: {e}")
    else:
        print("Введите номер процесса для остановки (или 'all' для всех, 'q' для выхода):")
        choice = input().strip()
        
        if choice.lower() == 'q':
            return
        elif choice.lower() == 'all':
            for proc in processes:
                try:
                    p = psutil.Process(proc['pid'])
                    p.terminate()
                    print(f"Процесс {proc['pid']} остановлен.")
                except Exception as e:
                    print(f"Ошибка при остановке процесса {proc['pid']}: {e}")
        else:
            try:
                idx = int(choice) - 1
                if 0 <= idx < len(processes):
                    p = psutil.Process(processes[idx]['pid'])
                    p.terminate()
                    print(f"Процесс {processes[idx]['pid']} остановлен.")
                else:
                    print("Неверный номер.")
            except ValueError:
                print("Неверный ввод.")
            except Exception as e:
                print(f"Ошибка: {e}")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nПрервано пользователем.")
    except Exception as e:
        print(f"Ошибка: {e}")

