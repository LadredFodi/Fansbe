from enum import Enum
from typing import Dict

class SubscriptionType(str, Enum):
    ELITE = "elite"
    VIP = "vip"
    BASIC = "basic"

class SubscriptionPrices:
    ELITE: float = 100.00
    VIP: float = 50.00
    BASIC: float = 19.99

    @classmethod
    def get_price(cls, subscription_type: SubscriptionType) -> float:
        prices: Dict[SubscriptionType, float] = {
            SubscriptionType.VIP: cls.VIP,
            SubscriptionType.BASIC: cls.BASIC,
            SubscriptionType.ELITE: cls.ELITE
        }
        return prices[subscription_type] 