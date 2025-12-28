#!/usr/bin/env python3

from __future__ import annotations
import os
import time
from dotenv import load_dotenv
from yandex_cloud_ml_sdk import YCloudML

# Загружаем переменные окружения из .env
load_dotenv()

messages_1 = [
    {
        "role": "system",
        "text": "Найди ошибки в тексте и исправь их",
    },
    {
        "role": "user",
        "text": """Ламинат подойдет для укладке на кухне или в детской 
комнате – он не боиться влаги и механических повреждений благодаря 
защитному слою из облицованных меламиновых пленок толщиной 0,2 мм и 
обработанным воском замкам.""",
    },
]

messages_2 = [
    {"role": "system", "text": "Найди ошибки в тексте и исправь их"},
    {"role": "user", "text": "Ашипки саме сибя ни исрпвят."},
]


def main():
    print("Инициализация YCloudML...")
    
    # Загружаем переменные из .env
    folder_id = os.getenv("YANDEX_FOLDER_ID")
    auth = os.getenv("YANDEX_API_KEY")
    
    if not folder_id or not auth:
        raise ValueError("Необходимо указать YANDEX_FOLDER_ID и YANDEX_API_KEY в файле .env")
    
    sdk = YCloudML(
        folder_id=folder_id,
        auth=auth,
    )
    
    print("Создание модели...")
    model = sdk.models.completions("yandexgpt")

    # Variant 1: wait for the operation to complete using 5-second sleep periods

    print("Variant 1:")

    operation = model.configure(temperature=0.5).run_deferred(messages_1)

    status = operation.get_status()
    while status.is_running:
        time.sleep(5)
        status = operation.get_status()

    result = operation.get_result()
    print(result)

    # Variant 2: wait for the operation to complete using the wait method

    print("Variant 2:")

    operation = model.run_deferred(messages_2)

    result = operation.wait()
    print(result)


if __name__ == "__main__":
    main()
