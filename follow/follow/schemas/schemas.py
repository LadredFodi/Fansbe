from pydantic import BaseModel
from enum import Enum
from config.constants import SubscriptionType


class SubscribeType(str, Enum):
    VIP = "vip"
    BASIC = "basic"
    ELITE = "elite"
    
    
    