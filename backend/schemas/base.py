from pydantic import BaseModel, ConfigDict, Field
from typing import Generic, TypeVar, Optional

T = TypeVar("T")


class BaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True, str_strip_whitespace=True)


class BaseResponse(BaseSchema, Generic[T]): # Универсальный ответ списком
    total: int = Field(ge=0, description="Общее кол-во записей")
    items: list[T]


class StatusResponse(BaseSchema):
    status: str = "ok"
    detail: Optional[str] = None
