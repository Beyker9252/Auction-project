from datetime import datetime
from typing import Optional, Literal
from pydantic import Field, model_validator

from .base import BaseSchema
from .profile import ProfileRead, ProfileRead
from config import ID_PATTERN


class UserCreate(BaseSchema): #Регистрация
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=4, max_length=128) # В открытом виде
    passconf: str = Field(min_length=4, max_length=128) # Подтверждение пароля

    @model_validator(mode="after")
    def check_passwords_match(self) -> "UserCreate":
        if self.password != self.passconf:
            raise ValueError("Пароли не совпадают")
        return self


class UserLogin(BaseSchema):
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=4, max_length=128)


class UserRead(BaseSchema): #Вся информация о пользователе для админа
    id: str = Field(pattern=ID_PATTERN)
    is_admin: bool = False
    username: str = Field(min_length=3, max_length=32)
    #password_hash: str = Field(max_length=255)
    balance: int = Field(ge=0)
    last_gift: Optional[datetime] = None
    profile: ProfileRead


class UserDetail(BaseSchema): #Публичная информация
    id: str = Field(pattern=ID_PATTERN)
    username: str = Field(min_length=3, max_length=32)
    profile: ProfileRead


class UserUsername(BaseSchema): #Супер краткая информация для записи в историю
    id: str = Field(pattern=ID_PATTERN)
    username: str = Field(min_length=3, max_length=32)


class UserMe(BaseSchema): #Информация о текущем пользователе
    #id: str = Field(pattern=ID_PATTERN)
    is_admin: bool = False
    username: str = Field(min_length=3, max_length=32)
    balance: int = Field(ge=0)
    last_gift: Optional[datetime] = None
    profile: ProfileRead


class UserAdminUpdate(BaseSchema):
    is_admin: Optional[bool] = None
    balance: Optional[int] = Field(None, ge=0)


class BalanceManageRequest(BaseSchema):
    action: Literal["add", "remove"]
    user_id: str = Field(pattern=ID_PATTERN)
    amount: int = Field(ge=1)


class Token(BaseSchema):
    access_token: str
    token_type: str = "bearer"
