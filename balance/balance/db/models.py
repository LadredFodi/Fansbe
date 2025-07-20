from sqlalchemy import Column, Integer, Numeric, Index
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class Transactions(Base):
    __tablename__ = "transactions"
    id = Column(Integer, primary_key=True, index=True)


class Balance(Base):
    __tablename__ = "balance"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, unique=True, nullable=False)
    amount = Column(Numeric(precision=12, scale=2), nullable=False, default=0)

    # Создаем индекс для быстрого поиска по user_id
    __table_args__ = (
        Index('idx_balance_user_id', 'user_id'),
    )