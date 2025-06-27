#!/usr/bin/env python3
"""
Тестовый скрипт для отправки события user_created в Kafka из Docker
Этот скрипт нужно запускать внутри Docker сети
"""

import asyncio
import json
from aiokafka import AIOKafkaProducer


async def send_user_created_event(user_id: int, bootstrap_servers='kafka:29092'):
    """Отправить событие создания пользователя"""
    producer = AIOKafkaProducer(
        bootstrap_servers=bootstrap_servers,
        value_serializer=lambda x: json.dumps(x).encode()
    )
    
    await producer.start()
    
    try:
        message = {"id": user_id}
        await producer.send_and_wait("user_created", message)
        print(f"Sent user_created event for user_id: {user_id}")
    finally:
        await producer.stop()


async def main():
    """Основная функция"""
    # Отправляем несколько тестовых событий
    for user_id in [1, 2, 3, 4, 5]:
        await send_user_created_event(user_id)
        await asyncio.sleep(1)  # Пауза между сообщениями


if __name__ == "__main__":
    asyncio.run(main()) 