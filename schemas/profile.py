from datetime import datetime
from typing import Optional
from pydantic import Field

from .base import BaseSchema
# from config import DEFAULT_AVATAR_PATH


class ProfileUpdate(BaseSchema):
    about: Optional[str] = Field(None, max_length=500, description="О себе")
    # Меняется отдельным эндпоинтом загрузки файла
    # avatar: Optional[str] = Field(None, max_length=255)


class ProfileRead(BaseSchema): # Облегченная схема для шапки профиля
    avatar: str
    about: Optional[str] = None
    registered_at: datetime


class ProfileMe(ProfileRead):
    balance: int = Field(ge=0)

