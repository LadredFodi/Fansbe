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
    
    async def send_purchase_response(self, request_id: str, success: bool, error: str = None):
        try:
            if not self.producer:
                await self.start_producer()
            
            if not self.producer:
                logger.warning(f"Skipping Kafka response for request_id {request_id} - producer not available")
                return
            
            message = {
                "request_id": request_id,
                "success": success,
                "error": error
            }
        
            future = await self.producer.send(
                settings.KAFKA_PURCHASE_RESPONSE_TOPIC, 
                message
            )
            
            asyncio.create_task(self._check_delivery(future, request_id))
            
            logger.info(f"Initiated sending purchase response for request_id: {request_id}, success: {success}")
        except Exception as e:
            logger.error(f"Failed to send purchase response for request_id {request_id}: {e}")
            if "Unable to bootstrap" in str(e) or "Connection" in str(e):
                self._connection_failed = True
    
    async def _check_delivery(self, future, request_id: str):
        try:
            record_metadata = await future
            logger.info(f"Successfully delivered purchase response for request_id {request_id} to {record_metadata.topic}[{record_metadata.partition}] at offset {record_metadata.offset}")
        except Exception as e:
            logger.error(f"Failed to deliver purchase response for request_id {request_id}: {e}")
    
    def reset_connection_status(self):
        self._connection_failed = False
        logger.info("Kafka connection status reset")


kafka_producer = KafkaProducer() 