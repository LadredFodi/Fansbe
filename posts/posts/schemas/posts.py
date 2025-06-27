from pydantic import BaseModel, model_validator
import json


class Post(BaseModel):
    description: str
    is_closed: bool = False
    is_vip: bool = False
    price: float | None = None
    
    @model_validator(mode='before')
    @classmethod
    def validate_to_json(cls, value):
        if isinstance(value, str):
            return cls(**json.loads(value))
        return value
    
