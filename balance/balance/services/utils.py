from sqlalchemy.ext.asyncio import AsyncSession
import logging
from decimal import Decimal
from typing import Optional

from db.models import Balance
from .selectors import get_balance_by_user_id

logger = logging.getLogger(__name__)


# Создаем баланс
async def create_balance(db: AsyncSession, user_id: int) -> Balance:
    try:
        logger.info(f"Attempting to create balance for user_id: {user_id}")
        
        existing_balance = await get_balance_by_user_id(db, user_id)
        if existing_balance:
            logger.info(f"Balance already exists for user_id: {user_id}")
            return existing_balance
        
        new_balance = Balance(
            user_id=user_id,
            amount=Decimal('0.00')  # Используем Decimal для Numeric поля
        )
        
        logger.info(f"Adding new balance to database: user_id={user_id}, amount=0.00")
        db.add(new_balance)
        await db.commit()
        await db.refresh(new_balance)
        
        logger.info(f"Successfully created balance for user_id: {user_id}, balance_id: {new_balance.id}")
        return new_balance
        
    except Exception as e:
        logger.error(f"Error creating balance for user_id {user_id}: {e}")
        await db.rollback()
        raise


# Проверяем достаточно ли средств на балансе
async def check_balance(db: AsyncSession, user_id: int, amount: Decimal) -> bool:
    try:
        balance = await get_balance_by_user_id(db, user_id)
        if not balance:
            logger.warning(f"Balance not found for user_id: {user_id}")
            return False
        
        has_enough = balance.amount >= amount
        logger.info(f"Balance check for user_id {user_id}: current={balance.amount}, required={amount}, sufficient={has_enough}")
        return has_enough
        
    except Exception as e:
        logger.error(f"Error checking balance for user_id {user_id}: {e}")
        return False


# Уменьшаем баланс
async def deduct_balance(db: AsyncSession, user_id: int, amount: Decimal) -> bool:
    try:
        balance = await get_balance_by_user_id(db, user_id)
        if not balance:
            logger.error(f"Balance not found for user_id: {user_id}")
            return False
        
        if balance.amount < amount:
            logger.warning(f"Insufficient funds for user_id {user_id}: current={balance.amount}, required={amount}")
            return False
        
        balance.amount -= amount
        await db.commit()
        await db.refresh(balance)
        
        logger.info(f"Successfully deducted {amount} from user_id {user_id}. New balance: {balance.amount}")
        return True
        
    except Exception as e:
        logger.error(f"Error deducting balance for user_id {user_id}: {e}")
        await db.rollback()
        return False


# Увеличиваем баланс
async def add_balance(db: AsyncSession, user_id: int, amount: Decimal) -> bool:
    try:
        balance = await get_balance_by_user_id(db, user_id)
        if not balance:
            logger.error(f"Balance not found for user_id: {user_id}")
            return False
        
        balance.amount += amount
        await db.commit()
        await db.refresh(balance)
        
        logger.info(f"Successfully added {amount} to user_id {user_id}. New balance: {balance.amount}")
        return True
        
    except Exception as e:
        logger.error(f"Error adding balance for user_id {user_id}: {e}")
        await db.rollback()
        return False


# Обработка покупки
async def process_purchase(db: AsyncSession, user_id: int, amount: Decimal) -> dict:
    try:
        logger.info(f"Processing purchase for user_id {user_id}, amount {amount}")
        
        # Проверяем баланс
        if not await check_balance(db, user_id, amount):
            return {
                "success": False,
                "error": "Недостаточно средств на балансе"
            }
        
        # Списываем средства
        if not await deduct_balance(db, user_id, amount):
            return {
                "success": False,
                "error": "Ошибка при списании средств"
            }
        
        logger.info(f"Purchase processed successfully for user_id {user_id}")
        return {
            "success": True,
            "error": None
        }
        
    except Exception as e:
        logger.error(f"Error processing purchase for user_id {user_id}: {e}")
        return {
            "success": False,
            "error": f"Внутренняя ошибка сервиса: {str(e)}"
        }
