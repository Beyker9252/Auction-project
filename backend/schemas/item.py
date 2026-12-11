from typing import Optional, Literal, TYPE_CHECKING
from pydantic import Field, model_validator
#from enum import Enum

from .base import BaseSchema
from .rarity import RarityShort
from .item_class import ItemClassRead
from config import ItemType, DEFAULT_ICON_PATH, ID_PATTERN


class ItemBase(BaseSchema):
    item_type: ItemType = Field(default=ItemType.REGULAR)
    name: str = Field(
        min_length=1,
        max_length=100,
        examples=["Пистолет Макарова"]
    )
    rarity_id: int = Field(gt=0)
    item_class_id: int = Field(gt=0)
    # is_usable: bool
    description: Optional[str] = Field(
        None,
        max_length=255,
        examples=["Пистолет Макарова - легендарный советский самозарядный пистолет калибра 9 мм, принятый на вооружение в 1951 году. Отличается простотой и выской надежностью"]
    )
    properties: Optional[dict[str, str | int | float]] = Field(
        None,
        description="Характеристики в формате JSON",
        examples=[{
            "Тип боеприпасов":"9х18 мм",
            "Объем магазина":"8",
            "Скорострельность":"300 в/мин",
            "Длина ствола":"93,5 мм",
            "Прицельная дальность":"50 м",
            "Эффективная дальность":"25 м",
            "Кучность стрельбы":"20,6 угл. мин",
            "Масса":"0,73 кг",
        }]
    )
    # icon: str = Field(default=DEFAULT_ICON_PATH, max_length=255)


class ItemCreate(ItemBase):
    @model_validator(mode="after")
    def validate_coupon_properties(self) -> "ItemCreate":
        if self.item_type == ItemType.CURRENCY_COUPON:
            if not self.properties or "amount" not in self.properties:
                raise ValueError("Для купона в properties обязательно поле 'amount'")
            amount = self.properties["amount"]
            if not isinstance(amount, int) or amount <=0:
                raise ValueError("Поле 'amount' должно быть натуральным числом")
        return self


class ItemUpdate(BaseSchema):
    item_type: Optional[ItemType] = None
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    rarity_id: Optional[int] = Field(None, gt=0)
    item_class_id: Optional[int] = Field(None, gt=0)
    description: Optional[str] = Field(None, max_length=255)
    properties: Optional[dict[str, str | int | float]] = None
    # icon: Optional[str] = Field(None, max_length=255)


class ItemRead(ItemBase):
    id: str = Field(pattern=ID_PATTERN)
    is_usable: bool
    icon: str = Field(max_length=255)


class ItemShort(BaseSchema):
    id: str = Field(pattern=ID_PATTERN)
    name: str = Field(min_length=1, max_length=100)
    rarity: RarityShort
    item_class_id: int
    icon: str = Field(max_length=255)

class ItemDetail(BaseSchema):
    name: str = Field(min_length=1, max_length=100)
    rarity: RarityShort
    item_class: ItemClassRead
    description: Optional[str] = Field(None, max_length=255)
    properties: Optional[dict[str, str | int | float]] = Field(
        None, description="Характеристики в формате JSON"
    )
    is_usable: bool
    icon: str = Field(max_length=255)
    price_history: list["PriceChartPoint"]

class ItemFilterParams(BaseSchema):
    search: Optional[str] = None
    rarity_ids: Optional[list[int]] = None
    group_ids: Optional[list[int]] = None
    item_class_ids: Optional[list[int]] = None
    sort_by: Literal["name", "rarity", "item_class"] = "name"
    sort_order: Literal["asc", "desc"] = "asc"


from .history import PriceChartPoint
ItemDetail.model_rebuild()
