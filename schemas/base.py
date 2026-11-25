from pydantic import BaseModel, ConfigDict, Field
from typing import Generic, TypeVar, Optional

T = TypeVar("T")


class BaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True, str_strip_whitespase=True)


class BaseResponse(BaseSchema, Generic[T]): # Универсальный ответ списком
    items: list[T]
    total: int = Field(ge=0, description="Общее кол-во записей")
    limit: Optional[int] = Field(default=None, ge=1, description="Лимит записей на странице")
    offset: int = Field(default=0, ge=0, description="Смещение от начала")


class StatusResponse(BaseSchema):
    status: str = "ok"
    detail: Optional[str] = None
