import json
import logging
import asyncio

from aiokafka import AIOKafkaProducer
from config.settings import settings

logger = logging.getLogger(__name__)


class KafkaProducer:
    def __init__(self):
        self.producer = None
        self._connection_failed = False
        self._request_counter = 0
    
    async def start_producer(self):
        """Инициализация Kafka producer"""
        try:
            self.producer = AIOKafkaProducer(
                bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
                value_serializer=lambda x: json.dumps(x).encode('utf-8'),
                request_timeout_ms=5000,
                retry_backoff_ms=1000
            )
            await self.producer.start()
            self._connection_failed = False
            logger.info("Kafka producer started successfully")
        except Exception as e:
            self._connection_failed = True
            logger.error(f"Failed to start Kafka producer: {e}")
            if self.producer:
                self.producer = None
    
    async def stop_producer(self):
        if self.producer:
            await self.producer.stop()
            logger.info("Kafka producer stopped")
    
  
    async def _check_delivery(self, future, user_id: int):
        try:
            record_metadata = await future
            logger.info(f"Successfully delivered user_created event for user_id {user_id} to {record_metadata.topic}[{record_metadata.partition}] at offset {record_metadata.offset}")
        except Exception as e:
            logger.error(f"Failed to deliver user_created event for user_id {user_id}: {e}")
    
    
    async def send_purchase_request(self, user_id: int, purchase_type: str, amount: float):
        """
        Отправляет запрос на покупку в Kafka
        
        Args:
            user_id: ID пользователя, который совершает покупку
            purchase_type: Тип покупки (vip, basic)
            amount: Сумма покупки
        """
        try:
            if not self.producer:
                await self.start_producer()
            
            if not self.producer:
                logger.warning("Skipping Kafka purchase request - producer not available")
                return None
            
            self._request_counter += 1
            request_id = f"subscribe_{user_id}_{self._request_counter}"
            
            message = {
                "user_id": user_id,
                "type": purchase_type,
                "request_id": request_id,
                "amount": amount
            }
        
            future = await self.producer.send(
                settings.KAFKA_PURCHASE_TOPIC, 
                message
            )
            
            asyncio.create_task(self._check_purchase_delivery(future, request_id))
            
            logger.info(f"Initiated sending purchase request with ID: {request_id} for user_id: {user_id}")
            return request_id
            
        except Exception as e:
            logger.error(f"Failed to send purchase request: {e}")
            if "Unable to bootstrap" in str(e) or "Connection" in str(e):
                self._connection_failed = True
            return None
    
    async def _check_purchase_delivery(self, future, request_id: str):
        try:
            record_metadata = await future
            logger.info(f"Successfully delivered purchase request {request_id} to {record_metadata.topic}[{record_metadata.partition}] at offset {record_metadata.offset}")
        except Exception as e:
            logger.error(f"Failed to deliver purchase request {request_id}: {e}")
    
    def reset_connection_status(self):
        self._connection_failed = False
        logger.info("Kafka connection status reset")


kafka_producer = KafkaProducer() 