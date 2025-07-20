import asyncio
import json
import logging
from typing import Dict, Any
from decimal import Decimal

from aiokafka import AIOKafkaConsumer
from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import settings
from db.db import new_session
from .utils import create_balance, process_purchase
from .kafka_producer import kafka_producer

logger = logging.getLogger(__name__)


class KafkaConsumer:
    def __init__(self):
        self.consumer = None
        self.running = False
    
    async def start_consumer(self):
        # Ждем немного перед подключением к Kafka
        await asyncio.sleep(10)
        
        logger.info(f"Kafka settings - Bootstrap servers: {settings.KAFKA_BOOTSTRAP_SERVERS}")
        logger.info(f"Kafka settings - Topics: {settings.KAFKA_USER_CREATED_TOPIC}, {settings.KAFKA_PURCHASE_TOPIC}")
        logger.info(f"Kafka settings - Group ID: {settings.KAFKA_GROUP_ID}")
        
        max_retries = 20
        retry_delay = 10
        
        for attempt in range(max_retries):
            try:
                logger.info(f"Attempting to start Kafka consumer (attempt {attempt + 1}/{max_retries})")
                
                self.consumer = AIOKafkaConsumer(
                    settings.KAFKA_USER_CREATED_TOPIC,
                    settings.KAFKA_PURCHASE_TOPIC,
                    bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
                    group_id=settings.KAFKA_GROUP_ID,
                    auto_offset_reset='earliest',
                    enable_auto_commit=True,
                    value_deserializer=lambda x: json.loads(x.decode('utf-8')),
                    request_timeout_ms=30000,
                    session_timeout_ms=30000,
                    heartbeat_interval_ms=10000
                )
                
                await self.consumer.start()
                self.running = True
                logger.info("Kafka consumer started successfully")
                
                try:
                    logger.info(f"Starting to consume messages from topics: {settings.KAFKA_USER_CREATED_TOPIC}, {settings.KAFKA_PURCHASE_TOPIC}")
                    async for message in self.consumer:
                        try:
                            logger.info(f"Received message from topic {message.topic}: {message.value}")
                            await self.handle_message(message.topic, message.value)
                        except Exception as e:
                            logger.error(f"Error processing message {message.value}: {e}")
                            # Продолжаем обработку следующих сообщений
                            continue
                except Exception as e:
                    logger.error(f"Error in Kafka consumer message loop: {e}")
                finally:
                    if self.consumer:
                        await self.consumer.stop()
                        logger.info("Kafka consumer stopped")
                return
                
            except Exception as e:
                logger.error(f"Failed to start Kafka consumer (attempt {attempt + 1}/{max_retries}): {e}")
                if self.consumer:
                    try:
                        await self.consumer.stop()
                    except:
                        pass
                    self.consumer = None
                
                if attempt < max_retries - 1:
                    logger.info(f"Retrying in {retry_delay} seconds...")
                    await asyncio.sleep(retry_delay)
                else:
                    logger.error("Failed to start Kafka consumer after all attempts")
                    # Не прерываем работу приложения, просто логируем ошибку
                    break
    
    async def handle_message(self, topic: str, message_data: Dict[str, Any]):
        """Обработка сообщений в зависимости от топика"""
        try:
            if topic == settings.KAFKA_USER_CREATED_TOPIC:
                await self.handle_balance_created_event(message_data)
            elif topic == settings.KAFKA_PURCHASE_TOPIC:
                await self.handle_purchase_request(message_data)
            else:
                logger.warning(f"Unknown topic: {topic}")
        except Exception as e:
            logger.error(f"Error handling message from topic {topic}: {e}")
    
    async def handle_balance_created_event(self, message_data: Dict[str, Any]):
        try:
            logger.info(f"Processing user_created event: {message_data}")
            
            user_id = message_data.get('id')
            if not user_id:
                logger.error("Missing user_id in message")
                return
            
            logger.info(f"Processing user_created event for user_id: {user_id}")
            
            # Проверяем подключение к базе данных
            try:
                async with new_session() as db:
                    logger.info("Database connection established")
                    try:
                        await create_balance(db, user_id)
                        logger.info(f"Successfully created balance for user_id: {user_id}")
                    except Exception as e:
                        logger.error(f"Error creating balance for user_id {user_id}: {e}")
                        await db.rollback()
                        # Не поднимаем исключение, просто логируем ошибку
                        logger.error(f"Failed to create balance for user_id {user_id}")
            except Exception as e:
                logger.error(f"Error connecting to database: {e}")
                # Не поднимаем исключение, просто логируем ошибку
                logger.error(f"Database connection failed")
                
        except Exception as e:
            logger.error(f"Error processing user_created event: {e}")
    
    async def handle_purchase_request(self, message_data: Dict[str, Any]):
        try:
            logger.info(f"Processing purchase request: {message_data}")
            
            request_id = message_data.get('request_id')
            user_id = message_data.get('user_id')
            purchase_type = message_data.get('type')
            amount = message_data.get('amount')
            
            if not all([request_id, user_id, purchase_type, amount]):
                logger.error(f"Missing required fields in purchase request: {message_data}")
                await kafka_producer.send_purchase_response(
                    request_id=request_id or "unknown",
                    success=False,
                    error="Неверный формат запроса"
                )
                return
            
            try:
                user_id = int(user_id)
                amount_decimal = Decimal(str(amount))
                
                logger.info(f"Processing purchase for user_id {user_id}, type {purchase_type}, amount {amount_decimal}")
                
                async with new_session() as db:
                    # Обрабатываем покупку
                    result = await process_purchase(db, user_id, amount_decimal)
                    
                    # Отправляем ответ
                    await kafka_producer.send_purchase_response(
                        request_id=request_id,
                        success=result['success'],
                        error=result.get('error')
                    )
                    
                    logger.info(f"Purchase request {request_id} processed: {result}")
                    
            except ValueError as e:
                logger.error(f"Invalid user_id or amount format in purchase request: {e}")
                await kafka_producer.send_purchase_response(
                    request_id=request_id,
                    success=False,
                    error="Неверный формат user_id или суммы"
                )
            except Exception as e:
                logger.error(f"Error processing purchase request: {e}")
                await kafka_producer.send_purchase_response(
                    request_id=request_id,
                    success=False,
                    error=f"Внутренняя ошибка сервиса: {str(e)}"
                )
                
        except Exception as e:
            logger.error(f"Error handling purchase request: {e}")
            # Пытаемся отправить ответ об ошибке
            try:
                request_id = message_data.get('request_id', 'unknown')
                await kafka_producer.send_purchase_response(
                    request_id=request_id,
                    success=False,
                    error="Ошибка обработки запроса"
                )
            except Exception as send_error:
                logger.error(f"Failed to send error response: {send_error}")
    
    async def stop_consumer(self):
        self.running = False
        if self.consumer:
            await self.consumer.stop()


kafka_consumer = KafkaConsumer() 