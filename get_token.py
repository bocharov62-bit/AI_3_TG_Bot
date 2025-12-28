import os
from dotenv import load_dotenv

try:
    from gigachat import GigaChat
except ImportError as e:
    GigaChat = None
    print("gigachat module is not installed. Please install it to use this module.")

# Загружаем переменные окружения из .env файла
load_dotenv()

# Получаем ключ авторизации из переменной окружения
credentials = os.getenv("GIGACHAT_CREDENTIALS")

if not credentials:
    raise ValueError("GIGACHAT_CREDENTIALS не найден в .env файле. Пожалуйста, создайте .env файл с вашим ключом.")

from pathlib import Path

# Получаем путь к сертификату
cert_path = Path(__file__).parent / "russian_trusted_root_ca.cer"

if cert_path.exists():
    # Устанавливаем переменные окружения для использования сертификата
    os.environ['SSL_CERT_FILE'] = str(cert_path)
    os.environ['REQUESTS_CA_BUNDLE'] = str(cert_path)
    print(f"Используется сертификат: {cert_path}")
else:
    print("Предупреждение: Сертификат russian_trusted_root_ca.cer не найден. Используется стандартная проверка SSL.")

giga = GigaChat(
   credentials=credentials,
)

response = giga.get_token()

print(response)