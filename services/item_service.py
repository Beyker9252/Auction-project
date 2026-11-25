from sqlalchemy.orm import Session
from app.models import Item, ItemType
from schemas.item import ItemCreate, ItemUpdate


def create_item(db: Session, item_in: ItemCreate, icon_path: str) -> Item:
    # Все кроме regular доступно для использования
    # Автоматическая установка флага is_usable=True
    is_usable = item_in.item_type != ItemType.REGULAR
    db_item = Item(
        **item_in.model_dump(),
        is_usable=is_usable,
        icon=icon_path
    )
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
