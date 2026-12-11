import random
from typing import Optional
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Inventory, Item, ItemType, Rarity, User, DEFAULT_ICON_PATH
from services.transfer_item import add_item_to_inventory, record_history
from schemas.item import ItemCreate, ItemUpdate


def _roll_item_from_case(db: Session, target_item_type: ItemType) -> Optional[Item]:
    rarities = db.scalars(select(Rarity).where(Rarity.weight > 0)).all()
    if not rarities:
        return None

    weights = [r.weight for r in rarities]
    chosen_rarity = random.choices(rarities, weights=weights, k=1)[0]

    candidates = db.scalars(
        select(Item)
        .options(joinedload(Item.rarity))
        .where(
            Item.rarity_id == chosen_rarity.id,
            Item.item_type == target_item_type,
        )
    ).all()

    if not candidates:
        return None

    return random.choice(candidates)


def create_item(db: Session, item_in: ItemCreate, icon_path: str = DEFAULT_ICON_PATH) -> Item:
    # Все кроме regular доступно для использования
    item_data = item_in.model_dump()
    if item_data.get("properties") is None:
        item_data["properties"] = {}

    item_data["is_usable"] = item_in.item_type != ItemType.REGULAR
    item_data["icon"] = icon_path

    db_item = Item(**item_data)
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    return db_item


def update_item(db: Session, db_item: Item, item_in: ItemUpdate) -> Item:
    # Автоматическая установка флага is_usable=True
    update_data = item_in.model_dump(exclude_unset=True)
    if "item_type" in update_data:
        update_data["is_usable"] = update_data["item_type"] != ItemType.REGULAR

    for field, value in update_data.items():
        setattr(db_item, field, value)

    db.commit()
    db.refresh(db_item)
    return db_item


def use_inventory_slot(
    db: Session,
    user: User,
    slot: Inventory,
) -> tuple[str, Optional[Item]]:
    item = slot.item

    if not item.is_usable:
        raise ValueError("Этот предмет нельзя использовать")

    if slot.quantity > 1:
        slot.quantity -= 1
    else:
        db.delete(slot)

    record_history(
        db=db,
        item_id=item.id,
        seller_id=user.id,
        buyer_id=None,
        quantity=1,
    )

    if item.item_type == ItemType.CURRENCY_COUPON:
        amount = 0
        if item.properties and isinstance(item.properties.get("amount"), (int, float)):
            amount = int(item.properties["amount"])

        if amount < 0:
            raise ValueError("Некорректный номинал купона")

        user.balance += amount
        return f"Купон активирован! Начислено {amount} валюты", None

    if item.item_type == ItemType.ITEM_CASE:
        dropped = _roll_item_from_case(db, ItemType.REGULAR)
        if not dropped:
            return "Кейс открыт, но внутри оказалось пусто", None

        add_item_to_inventory(
            db=db,
            user_id=user.id,
            item_id=dropped.id,
            quantity=1,
            is_transferable=slot.is_transferable,
        )
        record_history(
            db=db,
            item_id=dropped.id,
            seller_id=None,
            buyer_id=user.id,
            quantity=1,
        )
        return f"Вы открыли кейс и получили: {dropped.name}", dropped

    if item.item_type == ItemType.CURRENCY_CASE:
        dropped = _roll_item_from_case(db, ItemType.CURRENCY_COUPON)
        if not dropped:
            return "Кейс открыт, но внутри оказалось пусто", None

        add_item_to_inventory(
            db=db,
            user_id=user.id,
            item_id=dropped.id,
            quantity=1,
            is_transferable=False,
        )
        record_history(
            db=db,
            item_id=dropped.id,
            seller_id=None,
            buyer_id=user.id,
            quantity=1,
        )
        return f"Вы открыли кейс и получили: {dropped.name}", dropped

    raise ValueError("Данный тип предмета не поддерживает использование")
