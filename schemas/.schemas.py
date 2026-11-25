from datetime import datetime, timezone, timedelta
from enum import IntEnum
from typing import Optional, Any
from pydantic import BaseModel, Field, ConfigDict, field_validator, model_validator

from app.models import LotStatus
from config import DEFAULT_ICON_PATH, DEFAULT_AVATAR_PATH, DEFAULT_COLOR, DEFAULT_WEIGHT

ID_PATTERN = r"^[a-z0-9]{8}$"
class LotDuration(IntEnum):
    ONE_HOUR = 1
    SIX_HOURS = 6
    TWELWE_HOURS = 12
    TWENTY_FOUR_HOURS = 24

class BaseSchema(BaseModel):
    """Базовая схема с поддержкой чтения из ORM-моделей SQLAlchemy"""
    model_config = ConfigDict(from_attributes=True)

"""# Group
class GroupBase(BaseSchema):
    name: str = Field(min_length=1, max_length=50, description="Название группы")

class GroupCreate(GroupBase):
    pass

class GroupUpdate(BaseSchema):
    name: Optional[str] = Field(None, min_length=1, max_length=50)

class GroupRead(GroupBase):
    id: int

(BaseSchema):
    groups: list[GroupRead]
    count: int
"""
# Class
"""class ClassBase(BaseSchema):
    name: str = Field(min_length=1, max_length=50, description="Название класса")
    group_id: Optional[int] = Field(None, gt=0)

class ClassCreate(ClassBase):
    pass

class ClassUpdate(BaseSchema):
    name: Optional[str] = Field(None, min_length=1, max_length=50)
    group_id: Optional[int] = Field(None, gt=0)

class ClassRead(ClassBase):
    id: int

class ClassesResponse(BaseSchema):
    classes: list[ClassRead]
    count: int
"""
# Rarity
"""class RarityBase(BaseSchema):
    name: str = Field(min_length=1, max_length=50)
    color: str = Field(
        default=DEFAULT_COLOR,
        pattern=r"^#[0-9A-Fa-f]{6}$",
        description="HEX-код цвета в формате #RRGGBB"
    )
    weight: int = Field(default=DEFAULT_WEIGHT, ge=0, description="Вес выпадения")

class RarityCreate(RarityBase):
    pass

class RarityUpdate(BaseSchema):
    name: Optional[str] = Field(None, min_length=1, max_length=50)
    color: Optional[str] = Field(None, pattern=r"^#[0-9A-Fa-f]{6}$")
    weight: Optional[int] = Field(None, ge=0)

class RarityRead(RarityBase):
    id: int

class RaritiesResponse(BaseSchema):
    rarities: list[RarityRead]
    count: int
"""
# Item
"""class ItemBase(BaseSchema):
    name: str = Field(
        min_length=1,
        max_length=100,
        examples=["Пистолет Макарова"]
    )
    rarity_id: int = Field(gt=0)
    class_id: int = Field(gt=0)
    description: Optional[str] = Field(
        None,
        max_length=255,
        examples=["Пистолет Макарова - легендарный советский самозарядный пистолет калибра 9 мм, принятый на вооружение в 1951 году. Отличается простотой и выской надежностью"]
    )
    properties: Optional[dict[str, Any]] = Field(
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
    icon: str = Field(default=DEFAULT_ICON_PATH, max_length=255)

class ItemCreate(ItemBase):
    pass

class ItemUpdate(BaseSchema):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    rarity_id: Optional[int] = Field(None, gt=0)
    class_id: Optional[int] = Field(None, gt=0)
    description: Optional[str] = Field(None, max_length=255)
    properties: Optional[dict[str, Any]] = None
    icon: Optional[str] = Field(None, max_length=255)

class ItemRead(ItemBase):
    id: str = Field(pattern=ID_PATTERN)

class ItemsResponse(BaseSchema):
    items: list[ItemRead]
    count: int
"""
# Profile
"""class ProfileBase(BaseSchema):
    about_me: Optional[str] = Field(None, max_length=500)
    avatar: str = Field(default=DEFAULT_AVATAR_PATH, max_length=255)

class ProfileCreate(BaseSchema):
    pass

class ProfileUpdate(BaseSchema):
    about_me: Optional[str] = Field(None, max_length=500)
    avatar: Optional[str] = Field(None, max_length=255)

class ProfileRead(ProfileBase):
    id: int
    user_id: str
    registered_at: datetime
    balance: int = Field(ge=0)

class ProfilesResponse(BaseSchema):
    profiles: list[ProfileRead]
    count: int
"""
# User
"""class UserBase(BaseSchema):
    username: str = Field(
        min_length=2,
        max_length=31,
        pattern=r"^[a-zA-Z0-9_-]+$",
        description="Только латиница, цифры, дефис и нижнее подчеркивание"
    )

class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=128, description="Сырой пароль для хеширования")

class UserUpdate(BaseSchema):
    username: Optional[str] = Field(None, min_length=3, max_length=31, pattern=r"^[a-zA-Z0-9_-]+$")
    password: Optional[str] = Field(None, min_length=8, max_length=128)

class UserRead(UserBase):
    id: str = Field(pattern=ID_PATTERN)
    last_gift: Optional[datetime] = None
    profile: Optional[ProfileRead] = None

class UsersResponse(BaseSchema):
    users: list[UserRead]
    count: int
"""
# Inventory
"""class InventoryBase(BaseSchema):
    user_id: str = Field(pattern=ID_PATTERN)
    item_id: str = Field(pattern=ID_PATTERN)
    is_transferable: bool = True
    quantity: int = Field(default=1, ge=1, description="Количество предметов")

class InventoryCreate(InventoryBase):
    pass

class InventoryUpdate(BaseSchema):
    is_transferable: Optional[bool] = None
    quantity: Optional[int] = Field(None, ge=1)

class InventoryRead(InventoryBase):
    id: int

class InventoriesResponse(BaseSchema):
    inventory: list[InventoryRead]
    count: int
"""
# Lot
"""class LotCreate(BaseSchema):
    item_id: str = Field(pattern=ID_PATTERN)
    duration_hours: LotDuration = Field(
            default=LotDuration.TWELWE_HOURS,
            description="Время существования лота, ч"
    )
    bid_price: Optional[int] = Field(None, gt=0, description="Цена ставки")
    buyout_price: Optional[int] = Field(None, gt=0, description="Цена выкупа")

    @model_validator(mode="after")
    def validate_prices(self) -> "LotCreate":
        if self.bid_price is None and self.buyout_price is None:
            raise ValueError("Необходимо указать цену ставки или цену выкупа")
        if self.bid_price is not None and self.buyout_price is not None:
            if self.buyout_price <= self.bid_price:
                raise ValueError("Цена выкупа должна быть выше начальной ставки")
        return self
    @property
    def end_date(self) -> datetime:
        return datetime.now(timezone.utc) + timedelta(hours=self.duration_hours.value)

class LotBid(BaseSchema):
    Схема для совершения ставки на лот.
    bid_amount: int = Field(gt=0)

class LotRead(BaseSchema):
    id: int
    item_id: str
    seller_id: str
    bidder_id: Optional[str] = None
    status: LotStatus
    date: datetime
    bid_price: Optional[int] = None
    buyout_price: Optional[int] = None
"""
# History
"""class HistoryCreate(BaseSchema):
    item_id: str = Field(pattern=ID_PATTERN)
    seller_id: Optional[str] = Field(None, pattern=ID_PATTERN)
    buyer_id: Optional[str] = Field(None, pattern=ID_PATTERN)
    amount: int = Field(ge=0, description="Сумма сделки")

class HistoryUpdate(BaseSchema):
    pass

class HistoryRead(HistoryCreate):
    id: int
    date: datetime

class HistoriesResponse(BaseSchema):
    histories: list[HistoryRead]
    count: int
"""
# Message
"""class MessageBase(BaseSchema):
    head: Optional[str] = Field(None, max_length=63)
    body: str = Field(min_length=1, max_length=255)

class MessageCreate(MessageBase):
    pass

class MessageUpdate(BaseSchema):
    head: Optional[str] = Field(None, max_length=63)
    body: Optional[str] = Field(None, min_length=1, max_length=255)

class MessageRead(MessageBase):
    id: int

class MessagesResponse(BaseSchema):
    messages: list[MessageRead]
    count: int
"""
# Notification
"""class NotificationCreate(BaseSchema):
    user_id: str = Field(pattern=ID_PATTERN)
    message_id: int = Field(gt=0)
    values: Optional[dict[str, Any]] = None

class NotificationUpdate(BaseSchema):
    has_read: bool

class NotificationRead(BaseSchema):
    id: int
    user_id: str
    message_id: int
    date: datetime
    has_read: bool
    values: Optional[dict[str, Any]] = None

class NotificationsResponse(BaseSchema):
    notifications: list[NotificationRead]
    count: int
"""
