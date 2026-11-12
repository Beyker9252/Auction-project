import string
import secrets
from datetime import datetime
from typing import Optional
from enum import Enum
from sqlalchemy import String, Integer, Boolean, JSON, ForeignKey, Index, text, Enum as SQLEnum
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from config import DEFAULT_ICON_PATH, DEFAULT_AVATAR_PATH, DEFAULT_COLOR, DEFAULT_WEIGHT

class Base(DeclarativeBase):
    pass

ALPHABET = string.ascii_lowercase + string.digits
def GenerateId(length: int=8) -> str: # Создает уникальный 8значный айди
    return "".join(secrets.choice(ALPHABET) for _ in range(length))

class LotStatus(str, Enum):
    active = "active"
    sold = "sold"
    cancelled = "cancelled"

class Item(Base):
    __tablename__ = "items"

    id: Mapped[str] = mapped_column(String(8), primary_key=True, default=GenerateId)
    name: Mapped[str] = mapped_column(String(100))
    rarity_id: Mapped[int] = mapped_column(ForeignKey("rarities.id"))
    class_id: Mapped[int] = mapped_column(ForeignKey("classes.id"))
    description: Mapped[Optional[str]] = mapped_column(String(255))
    properties: Mapped[Optional[dict]] = mapped_column(JSON)
    icon: Mapped[str] = mapped_column(String(255), default=DEFAULT_ICON_PATH)

class Rarity(Base):
    __tablename__ = "rarities"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50))
    color: Mapped[str] = mapped_column(String(7), default=DEFAULT_COLOR)
    weight: Mapped[int] = mapped_column(default=DEFAULT_WEIGHT)

class Class(Base):
    __tablename__ = "classes"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50))
    group_id: Mapped[Optional[int]] = mapped_column(ForeignKey("groups.id"))

class Group(Base):
    __tablename__ = "groups"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50))

class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(8), primary_key=True, default = GenerateId)
    username: Mapped[str] = mapped_column(String(31), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    last_gift: Mapped[Optional[datetime]] = mapped_column()
    
    #Каскадное удаление профиля вместе с юзером
    profile = relationship("Profile", back_populates="user", uselist=False, cascade="all, delete-orphan")

class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    registered_at: Mapped[datetime] = mapped_column(server_default=text("(datetime('now'))"))
    balance: Mapped[int] = mapped_column(default=0)
    about_me: Mapped[Optional[str]] = mapped_column(String(500))
    avatar: Mapped[str] = mapped_column(String(255), default=DEFAULT_AVATAR_PATH)

    #Каскадное удаление юзера вместе с профилем
    user = relationship("User", back_populates="profile")

class Inventory(Base):
    __tablename__ = "inventories"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(String(8), ForeignKey("users.id", ondelete="CASCADE"))
    item_id: Mapped[str] = mapped_column(String(8), ForeignKey("items.id", ondelete="CASCADE"))
    is_transferable: Mapped[bool] = mapped_column(default=True)
    quantity: Mapped[int] = mapped_column(default=1)

    __table_args__ = (
        Index("uix_user_item", "user_id", "item_id", "is_transferable", unique=True),
    )

class History(Base):
    __tablename__ = "history"

    id: Mapped[int] = mapped_column(primary_key=True)
    item_id: Mapped[str] = mapped_column(String(8), ForeignKey("items.id"))
    seller_id: Mapped[Optional[str]] = mapped_column(String(8), ForeignKey("users.id", ondelete="SET NULL"))
    buyer_id: Mapped[Optional[str]] = mapped_column(String(8), ForeignKey("users.id", ondelete="SET NULL"))
    date: Mapped[datetime] = mapped_column(server_default=text("(datetime('now'))"))
    amount: Mapped[int] = mapped_column()

class Lot(Base):
    __tablename__ = "lots"

    id: Mapped[int] = mapped_column(primary_key=True)
    item_id: Mapped[str] = mapped_column(String(8), ForeignKey("items.id"))
    seller_id: Mapped[str] = mapped_column(String(8), ForeignKey("users.id"))
    bidder_id: Mapped[Optional[str]] = mapped_column(String(8), ForeignKey("users.id"))
    status: Mapped[LotStatus] = mapped_column(SQLEnum(LotStatus), default=LotStatus.active)
    date: Mapped[datetime] = mapped_column() # Дата и время окончания лота
    bid_price: Mapped[Optional[int]] = mapped_column()
    buyout_price: Mapped[Optional[int]] = mapped_column()

"""class Statuses(Base):
    __tablename__ = "statuses"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(63), nullable=True) #Расшифровка, нигде не используется """

class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(String(8), ForeignKey("users.id", ondelete="CASCADE"))
    message_id: Mapped[int] = mapped_column(ForeignKey("messages.id"))
    date: Mapped[datetime] = mapped_column(server_default=text("(datetime('now'))"))
    has_read: Mapped[bool] = mapped_column(default=False)
    values: Mapped[Optional[dict]] = mapped_column(JSON) # Значения для разных типов уведомлений (сумма сделок, юзернеймы и т.п.)

class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    head: Mapped[Optional[str]] = mapped_column(String(63))
    body: Mapped[str] = mapped_column(String(255))
