import string
import secrets
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Integer, Boolean, JSON, ForeignKey, Index, text, Enum as SQLEnum
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from config import DEFAULT_ICON_PATH, DEFAULT_AVATAR_PATH, DEFAULT_COLOR, DEFAULT_WEIGHT
from config import LotStatus, ItemType


class Base(DeclarativeBase):
    pass


ALPHABET = string.ascii_lowercase + string.digits
def GenerateId(length: int=8) -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(length))


class Group(Base):
    __tablename__ = "groups"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50))

    item_class: Mapped[list["ItemClass"]] = relationship(back_populates="group")


class ItemClass(Base):
    __tablename__ = "item_classes"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50))
    group_id: Mapped[Optional[int]] = mapped_column(ForeignKey("groups.id"))

    group: Mapped[Optional["Group"]] = relationship(back_populates="item_class")
    items: Mapped[list["Item"]] = relationship(back_populates="item_class")


class Rarity(Base):
    __tablename__ = "rarities"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50))
    color: Mapped[str] = mapped_column(String(7), default=DEFAULT_COLOR)
    weight: Mapped[int] = mapped_column(default=DEFAULT_WEIGHT)

    items: Mapped[list["Item"]] = relationship(back_populates="rarity")


class Item(Base):
    __tablename__ = "items"

    id: Mapped[str] = mapped_column(String(8), primary_key=True, default=GenerateId)
    item_type: Mapped[ItemType] = mapped_column(SQLEnum(ItemType), default=ItemType.REGULAR, nullable=False)
    name: Mapped[str] = mapped_column(String(100))
    rarity_id: Mapped[int] = mapped_column(ForeignKey("rarities.id"))
    item_class_id: Mapped[int] = mapped_column(ForeignKey("item_classes.id"))
    is_usable: Mapped[bool] = mapped_column(default=False)
    description: Mapped[Optional[str]] = mapped_column(String(255))
    properties: Mapped[dict] = mapped_column(JSON, default=dict)
    icon: Mapped[str] = mapped_column(String(255), default=DEFAULT_ICON_PATH)

    rarity: Mapped["Rarity"] = relationship(back_populates="items")
    item_class: Mapped[Optional["ItemClass"]] = relationship(back_populates="items")


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(8), primary_key=True, default = GenerateId)
    is_admin: Mapped[bool] = mapped_column(default=False)
    username: Mapped[str] = mapped_column(String(32), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    last_gift: Mapped[Optional[datetime]] = mapped_column()
    balance: Mapped[int] = mapped_column(default=0)
    
    profile: Mapped["Profile"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    inventory: Mapped[list["Inventory"]] = relationship(back_populates="user")
    notifications: Mapped[list["Notification"]] = relationship(back_populates="user")
    sales_history: Mapped[list["History"]] = relationship(
        foreign_keys="History.seller_id", back_populates="seller"
    )
    purchases_history: Mapped[list["History"]] = relationship(
        foreign_keys="History.buyer_id", back_populates="buyer"
    )
    created_lots: Mapped[list["Lot"]] = relationship(
        foreign_keys="Lot.seller_id", back_populates="seller"
    )
    bidded_lots: Mapped[list["Lot"]] = relationship(
        foreign_keys="Lot.bidder_id", back_populates="bidder"
    )


class Profile(Base):
    __tablename__ = "profiles"

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    registered_at: Mapped[datetime] = mapped_column(server_default=text("(datetime('now'))"))
    about: Mapped[Optional[str]] = mapped_column(String(500))
    avatar: Mapped[str] = mapped_column(String(255), default=DEFAULT_AVATAR_PATH)

    user: Mapped["User"] = relationship(back_populates="profile")


class Inventory(Base):
    __tablename__ = "inventory"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(String(8), ForeignKey("users.id"))
    item_id: Mapped[str] = mapped_column(String(8), ForeignKey("items.id"))
    is_transferable: Mapped[bool] = mapped_column(default=True)
    quantity: Mapped[int] = mapped_column(default=1)

    __table_args__ = (
        Index("uix_user_item", "user_id", "item_id", "is_transferable", unique=True),
    )

    user: Mapped["User"] = relationship(back_populates="inventory")
    item: Mapped["Item"] = relationship()  # Обратная связь в Item обычно не нужна


class History(Base):
    __tablename__ = "history"

    id: Mapped[int] = mapped_column(primary_key=True)
    item_id: Mapped[str] = mapped_column(String(8), ForeignKey("items.id"))
    seller_id: Mapped[Optional[str]] = mapped_column(String(8), ForeignKey("users.id"))
    buyer_id: Mapped[Optional[str]] = mapped_column(String(8), ForeignKey("users.id"))
    date: Mapped[datetime] = mapped_column(server_default=text("(datetime('now'))"))
    amount: Mapped[int] = mapped_column()

    item: Mapped["Item"] = relationship()
    seller: Mapped[Optional["User"]] = relationship(
        foreign_keys=[seller_id], back_populates="sales_history"
    )
    buyer: Mapped[Optional["User"]] = relationship(
        foreign_keys=[buyer_id], back_populates="purchases_history"
    )


class Lot(Base):
    __tablename__ = "lots"

    id: Mapped[int] = mapped_column(primary_key=True)
    item_id: Mapped[str] = mapped_column(String(8), ForeignKey("items.id"))
    seller_id: Mapped[str] = mapped_column(String(8), ForeignKey("users.id"))
    bidder_id: Mapped[Optional[str]] = mapped_column(String(8), ForeignKey("users.id"))
    status: Mapped[LotStatus] = mapped_column(SQLEnum(LotStatus), default=LotStatus.ACTIVE)
    date: Mapped[datetime] = mapped_column() # Дата и время окончания лота
    bid_price: Mapped[Optional[int]] = mapped_column()
    buyout_price: Mapped[Optional[int]] = mapped_column()

    item: Mapped["Item"] = relationship()
    seller: Mapped["User"] = relationship(
        foreign_keys=[seller_id], back_populates="created_lots"
    )
    bidder: Mapped[Optional["User"]] = relationship(
        foreign_keys=[bidder_id], back_populates="bidded_lots"
    )

    @property
    def seller_username(self) -> str:
        return self.seller.username


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    head: Mapped[Optional[str]] = mapped_column(String(64))
    body: Mapped[str] = mapped_column(String(255))


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(String(8), ForeignKey("users.id"))
    message_id: Mapped[str] = mapped_column(String(64), ForeignKey("messages.id", ondelete="RESTRICT"))
    date: Mapped[datetime] = mapped_column(server_default=text("(datetime('now'))"))
    has_read: Mapped[bool] = mapped_column(default=False)
    values: Mapped[Optional[dict]] = mapped_column(JSON) # Значения для разных типов уведомлений (сумма сделок, юзернеймы и т.п.)

    user: Mapped["User"] = relationship(back_populates="notifications")
    message: Mapped["Message"] = relationship()
