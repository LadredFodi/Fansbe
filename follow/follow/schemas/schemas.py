from pydantic import BaseModel
from enum import Enum
from typing import List
from config.constants import SubscriptionType


class SubscribeType(str, Enum):
    VIP = "vip"
    BASIC = "basic"
    ELITE = "elite"
    
    
class FollowStats(BaseModel):
    following_count: int
    followers_count: int
    
    
class FollowLists(BaseModel):
    following_ids: List[int]  # ID пользователей, на которых подписан
    followers_ids: List[int]  # ID пользователей, которые подписаны
    
    
    