from fastapi import APIRouter, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import logging

from database.db import SessionDep, setup_db
from services.utils import follow_user, unfollow_user, subscribe_on_user, unsubscribe_from_user
from schemas.schemas import SubscribeType
from services.kafka_consumer import kafka_consumer
from services.utils import get_user_id_from_token

router = APIRouter()
security = HTTPBearer()

logging.basicConfig(level=logging.INFO)


@router.post('/setup-db')
async def setup_database():
    await setup_db()
    return {'ok': True}


@router.post('/follow/{target_id}')
async def follow(target_id: int, db: SessionDep, token: HTTPAuthorizationCredentials = Depends(security)):
    user_id = get_user_id_from_token(token.credentials)
    await follow_user(user_id, target_id, db)
    
    return {'success': f'Теперь вы следуете за {target_id}!'}


@router.post('/unfollow/{target_id}')
async def unfollow(target_id: int, db: SessionDep, token: HTTPAuthorizationCredentials = Depends(security)):
    user_id = get_user_id_from_token(token.credentials)
    await unfollow_user(user_id, target_id, db)
    
    return {'success': f'Вы больше не следуете за {target_id}!'}


@router.post('/subscribe/{target_id}')
async def subscribe(type: SubscribeType, target_id: int, db: SessionDep, token: HTTPAuthorizationCredentials = Depends(security)):
    # Проверяем состояние консьюмера перед обработкой подписки
    if not kafka_consumer.consumer or kafka_consumer._connection_failed:
        logging.error("Kafka consumer is not available!")
        await kafka_consumer.start_consumer()  # Пробуем перезапустить
        if not kafka_consumer.consumer or kafka_consumer._connection_failed:
            return {'error': 'Сервис временно недоступен. Попробуйте позже.'}
    
    user_id = get_user_id_from_token(token.credentials)
    await subscribe_on_user(user_id, type, target_id, db)
    
    return {'success': f'Теперь вы подписаны на {target_id}!'}


@router.post('/unsubscribe/{target_id}')
async def unsubscribe(target_id: int, db: SessionDep, token: HTTPAuthorizationCredentials = Depends(security)):
    user_id = get_user_id_from_token(token.credentials)
    await unsubscribe_from_user(user_id, target_id, db)
    
    return {'success': f'Вы отподписались от {target_id}!'}