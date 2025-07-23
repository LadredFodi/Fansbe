from fastapi import APIRouter, Header, HTTPException, Depends
import logging

from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from db.db import setup_db, SessionDep
from services.selectors import get_balance_by_user_id
from services.utils import create_balance, send_tip, decode_access_token
from decimal import Decimal

router = APIRouter()


logger = logging.getLogger(__name__)

security = HTTPBearer()

@router.post('/setup-db')
async def setup_database():
    await setup_db()
    return {'ok': True}


@router.get('/all-balance')
async def get_balance(user_id: int, db: SessionDep):
    try:
        response = await get_balance_by_user_id(db, user_id)
        if response:
            return {'balance': {'user_id': response.user_id, 'amount': float(response.amount)}}
        else:
            return {'balance': None}
    except Exception as e:
        logger.error(f"Error getting balance for user_id {user_id}: {e}")
        return {'error': str(e)}


@router.post('/create-balance/{user_id}')
async def create_balance_manual(user_id: int, db: SessionDep):
    """Тестовый эндпоинт для создания баланса вручную"""
    try:
        balance = await create_balance(db, user_id)
        return {'success': True, 'balance': {'user_id': balance.user_id, 'amount': float(balance.amount)}}
    except Exception as e:
        logger.error(f"Error creating balance for user_id {user_id}: {e}")
        return {'success': False, 'error': str(e)}


@router.post('/add-balance/{user_id}')
async def add_balance_manual(user_id: int, amount: float, db: SessionDep):
    """Тестовый эндпоинт для пополнения баланса"""
    try:
        from services.utils import add_balance
        
        result = await add_balance(db, user_id, Decimal(str(amount)))
        if result:
            balance = await get_balance_by_user_id(db, user_id)
            return {
                'success': True, 
                'balance': {'user_id': balance.user_id, 'amount': float(balance.amount)}
            }
        else:
            return {'success': False, 'error': 'Failed to add balance'}
    except Exception as e:
        logger.error(f"Error adding balance for user_id {user_id}: {e}")
        return {'success': False, 'error': str(e)}


@router.post('/tip')
async def tip_user(
    target_id: int,
    amount: float,
    db: SessionDep,
    token: HTTPAuthorizationCredentials = Depends(security)
):
    from_user_id = decode_access_token(token.credentials)
    if not from_user_id:
        raise HTTPException(status_code=401, detail='Некорректный токен')
    result = await send_tip(db, from_user_id, target_id, Decimal(str(amount)))
    if result.get('success'):
        return result
    raise HTTPException(status_code=400, detail=result.get('error', 'Ошибка перевода'))


