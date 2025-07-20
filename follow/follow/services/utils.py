import jwt
from fastapi import HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import select, and_, func
from typing import Optional, List, Tuple

from database.db import SessionDep
from database.models import Follows, Subscribers
from schemas.schemas import SubscribeType, FollowStats, FollowLists
from config.constants import SubscriptionPrices, SubscriptionType
from config.settings import settings
from services.kafka_producer import kafka_producer
from services.kafka_consumer import kafka_consumer



async def check_follow(token: int, target_id: int, db: SessionDep):
    existing_follow = await db.execute(
        select(Follows).where(
            and_(
                Follows.follower_id == token,
                Follows.target_id == target_id
            )
        )
    )
    
    return existing_follow


async def check_subscribe(token: int, target_id: int, db: SessionDep):
    existing_subscribe = await db.execute(
        select(Subscribers).where(
            and_(
                Subscribers.subscriber_id == token,
                Subscribers.target_id == target_id
            )
        )
    )
    
    return existing_subscribe


async def follow_user(token: int, target_id: int, db: SessionDep):
    if token == target_id:
        raise HTTPException(status_code=400, detail='Нельзя следовать за собой!')
    
    existing_follow = await check_follow(token, target_id, db)  
    if existing_follow.scalar():
        raise HTTPException(status_code=400, detail=f'Вы уже следуете за {target_id}!')
    
    follow = Follows(
        follower_id=token,
        target_id=target_id
    )
    db.add(follow)
    await db.commit()
    
    
async def unfollow_user(token: int, target_id: int, db: SessionDep):
    if token == target_id:
        raise HTTPException(status_code=400, detail='Вы не можете не следовать за собой!')
    
    existing_follow = await check_follow(token, target_id, db)
    
    follow = existing_follow.scalar()
    if not follow:
        raise HTTPException(
            status_code=404,
            detail=f'Вы не следуете за {target_id}!'
        )
        
    await db.delete(follow)
    await db.commit()
    
    
async def subscribe_on_user(token: int, type: SubscribeType, target_id: int, db: SessionDep):
    if token == target_id:
        raise HTTPException(status_code=400, detail='Нельзя подписаться на себя!')
    
    existing_subscribe = await check_subscribe(token, target_id, db)  
    if existing_subscribe.scalar():
        raise HTTPException(status_code=400, detail=f'Вы уже подписаны на {target_id}!')
    
    # Преобразуем тип подписки в SubscriptionType
    subscription_type = SubscriptionType(type.value)
    subscription_price = SubscriptionPrices.get_price(subscription_type)
    
    # Отправляем запрос на покупку в Kafka
    request_id = await kafka_producer.send_purchase_request(
        user_id=token,
        purchase_type=type.value,
        amount=subscription_price
    )
    
    if not request_id:
        raise HTTPException(
            status_code=500,
            detail="Не удалось обработать запрос на подписку. Попробуйте позже."
        )
        
    # Ожидаем ответ от сервиса баланса
    response = await kafka_consumer.wait_for_response(request_id)
    
    if not response:
        raise HTTPException(
            status_code=500,
            detail="Тайм-аут при обработке платежа. Попробуйте позже."
        )
        
    if not response.get('success'):
        raise HTTPException(
            status_code=400,
            detail=response.get('error', 'Ошибка при обработке платежа')
        )
    
    subscribe = Subscribers(
        subscriber_id=token,
        target_id=target_id,
        subscribe_type=type.value
    )
    db.add(subscribe)
    await db.commit()
    
    
async def unsubscribe_from_user(token: int, target_id: int, db: SessionDep):
    if token == target_id:
        raise HTTPException(status_code=400, detail='Вы не можете отписаться от себя!')
    
    existing_subscribe = await check_subscribe(token, target_id, db)
    
    subscribe = existing_subscribe.scalar()
    if not subscribe:
        raise HTTPException(
            status_code=404,
            detail=f'Вы не подписаны на {target_id}!'
        )
        
    await db.delete(subscribe)
    await db.commit()


async def get_follow_stats(user_id: int, db: SessionDep) -> FollowStats:
    # Подсчитываем количество подписок (за кем следит пользователь)
    following_count = await db.execute(
        select(func.count()).where(Follows.follower_id == user_id)
    )
    following_count = following_count.scalar()

    # Подсчитываем количество подписчиков (кто следит за пользователем)
    followers_count = await db.execute(
        select(func.count()).where(Follows.target_id == user_id)
    )
    followers_count = followers_count.scalar()

    return FollowStats(
        following_count=following_count,
        followers_count=followers_count
    )


async def get_follow_lists(user_id: int, db: SessionDep) -> FollowLists:
    # Получаем ID пользователей, на которых подписан
    following_query = await db.execute(
        select(Follows.target_id).where(Follows.follower_id == user_id)
    )
    following_ids = [row[0] for row in following_query]

    # Получаем ID пользователей, которые подписаны
    followers_query = await db.execute(
        select(Follows.follower_id).where(Follows.target_id == user_id)
    )
    followers_ids = [row[0] for row in followers_query]

    return FollowLists(
        following_ids=following_ids,
        followers_ids=followers_ids
    )


# Декодируем JWT
def decode_jwt_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Токен истек"
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный токен"
        )


# Получаем id из токена
def get_user_id_from_token(token: str) -> int:
    payload = decode_jwt_token(token)
    user_id = payload.get("id")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Не удалось извлечь user_id из токена"
        )
    return int(user_id)