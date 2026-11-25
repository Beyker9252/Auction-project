from datetime import datetime
from typing import Optional
from pydantic import Field, model_validator

from .base import BaseSchema
from .profile import ProfileRead, ProfileMe


class UserCreate(BaseSchema): #Регистрация
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=4, max_length=128) # В открытом виде
    passconf: str = Field(min_length=4, max_length=128) # Подтверждение пароля

    @model_validator(mode="after")
    def check_passwords_match(self) -> "UserCreate":
        if self.password != self.passconf:
            raise ValueError("Пароли не совпадают")
        return self


class UserLogin(BaseSchema): #Вход
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=4, max_length=128)


class UserRead(BaseSchema): #Публичная информация
    id: str
    username: str
    #last_gift: Optional[datetime] = None
    profile: ProfileRead


class UserMe(BaseSchema): #Информация о текущем пользователе
    id: str
    username: str
    last_gift: Optional[datetime] = None
    is_admin: bool = False
    profile: ProfileMe


class Token(BaseSchema):
    access_token: str
    token_type: str = "bearer"
