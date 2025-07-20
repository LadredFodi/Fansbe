import json
import logging
import asyncio
from typing import Dict, Optional, Callable, Awaitable
from datetime import datetime, timedelta

from aiokafka import AIOKafkaConsumer
from config.settings import settings

logger = logging.getLogger(__name__)

class KafkaConsumer:
    def __init__(self):
        self.consumer = None
        self._connection_failed = False
        self._pending_requests: Dict[str, asyncio.Future] = {}
        self._cleanup_task: Optional[asyncio.Task] = None
        self._consume_task: Optional[asyncio.Task] = None
        
    async def start_consumer(self):
        """Инициализация Kafka consumer"""
        try:
            logger.info("Starting Kafka consumer...")
            self.consumer = AIOKafkaConsumer(
                settings.KAFKA_PURCHASE_RESPONSE_TOPIC,
                bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
                value_deserializer=lambda m: json.loads(m.decode('utf-8')),
                group_id='follow_service_group',
                auto_offset_reset='latest'
            )
            
            await self.consumer.start()
            self._connection_failed = False
            logger.info("Kafka consumer started successfully")
            
            # Запускаем фоновые задачи
            self._consume_task = asyncio.create_task(self._consume_messages())
            self._cleanup_task = asyncio.create_task(self._cleanup_expired_requests())
            
            logger.info("Background tasks started")
            
        except Exception as e:
            self._connection_failed = True
            logger.error(f"Failed to start Kafka consumer: {str(e)}", exc_info=True)
            if self.consumer:
                await self.consumer.stop()
                self.consumer = None
                
    async def stop_consumer(self):
        """Остановка консьюмера"""
        logger.info("Stopping Kafka consumer...")
        
        if self._consume_task:
            self._consume_task.cancel()
            try:
                await self._consume_task
            except asyncio.CancelledError:
                pass
        
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
                
        if self.consumer:
            await self.consumer.stop()
            logger.info("Kafka consumer stopped")
            
    async def _consume_messages(self):
        """Фоновая задача для получения сообщений"""
        logger.info("Starting message consumption loop")
        while True:
            try:
                async for message in self.consumer:
                    logger.info(f"Received message: {message.value}")
                    await self._process_message(message.value)
            except asyncio.CancelledError:
                logger.info("Message consumption loop cancelled")
                break
            except Exception as e:
                logger.error(f"Error in consume messages loop: {str(e)}", exc_info=True)
                if "Connection" in str(e):
                    self._connection_failed = True
                await asyncio.sleep(1)  # Небольшая пауза перед повторной попыткой
                
    async def _process_message(self, message: dict):
        """Обработка полученного сообщения"""
        try:
            logger.info(f"Processing message: {message}")
            request_id = message.get('request_id')
            if not request_id:
                logger.error("Received message without request_id")
                return
                
            logger.info(f"Current pending requests: {list(self._pending_requests.keys())}")
            future = self._pending_requests.get(request_id)
            if future and not future.done():
                future.set_result(message)
                logger.info(f"Successfully processed response for request {request_id}")
            else:
                logger.warning(f"Received response for unknown request {request_id}. Future exists: {future is not None}, Done: {future.done() if future else None}")
                
        except Exception as e:
            logger.error(f"Error processing message: {str(e)}", exc_info=True)
            
    async def wait_for_response(self, request_id: str, timeout: float = 30.0) -> Optional[dict]:
        """
        Ожидание ответа на конкретный запрос
        
        Args:
            request_id: ID запроса
            timeout: Таймаут ожидания в секундах
            
        Returns:
            dict: Ответ от сервиса баланса или None в случае таймаута
        """
        logger.info(f"Waiting for response to request {request_id}")
        
        if not self.consumer:
            logger.error("Consumer not started")
            return None
            
        if not self._consume_task or self._consume_task.done():
            logger.error("Consume task is not running")
            return None
            
        future = asyncio.Future()
        self._pending_requests[request_id] = future
        logger.info(f"Added request {request_id} to pending requests. Current pending: {list(self._pending_requests.keys())}")
        
        try:
            response = await asyncio.wait_for(future, timeout=timeout)
            logger.info(f"Received response for request {request_id}: {response}")
            return response
        except asyncio.TimeoutError:
            logger.warning(f"Timeout waiting for response to request {request_id}")
            return None
        finally:
            self._pending_requests.pop(request_id, None)
            logger.info(f"Removed request {request_id} from pending requests. Remaining: {list(self._pending_requests.keys())}")
            
    async def _cleanup_expired_requests(self):
        """Периодическая очистка устаревших запросов"""
        logger.info("Starting cleanup task")
        while True:
            try:
                await asyncio.sleep(60)  # Проверяем каждую минуту
                current_time = datetime.now()
                expired_requests = [
                    request_id
                    for request_id, future in self._pending_requests.items()
                    if not future.done() and (current_time - future.get_loop().time()) > timedelta(minutes=5)
                ]
                
                for request_id in expired_requests:
                    future = self._pending_requests.pop(request_id)
                    if not future.done():
                        future.set_exception(asyncio.TimeoutError())
                        logger.warning(f"Cleaned up expired request {request_id}")
                        
            except asyncio.CancelledError:
                logger.info("Cleanup task cancelled")
                break
            except Exception as e:
                logger.error(f"Error in cleanup task: {str(e)}", exc_info=True)
                await asyncio.sleep(5)  # Короткая пауза перед повторной попыткой
                
    def reset_connection_status(self):
        """Сброс статуса соединения"""
        self._connection_failed = False
        logger.info("Kafka connection status reset")


# Создаем глобальный экземпляр консьюмера
kafka_consumer = KafkaConsumer()
