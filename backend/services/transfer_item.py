from typing import Optional
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.models import Inventory, History


def add_item_to_inventory(
    db: Session,
    user_id: str,
    item_id: str,
    quantity: int = 1,
    is_transferable: bool = True
) -> Inventory:
    if quantity <= 0:
        raise ValueError("Количество должно быть больше нуля")

    inv_slot = db.query(Inventory).filter(
        Inventory.user_id == user_id,
        Inventory.item_id == item_id,
        Inventory.is_transferable == is_transferable
    ).first()

    if inv_slot:
        inv_slot.quantity += quantity
    else:
        inv_slot = Inventory(
            user_id=user_id,
            item_id=item_id,
            is_transferable=is_transferable,
            quantity=quantity
        )
        db.add(inv_slot)

    return inv_slot


def remove_item_from_inventory(
    db: Session,
    user_id: str,
    item_id: str,
    quantity: int = 1,
    is_transferable: bool = True
) -> None:
    if quantity <= 0:
        raise ValueError("Количество должно быть больше нуля")

    inv_slot = db.query(Inventory).filter(
        Inventory.user_id == user_id,
        Inventory.item_id == item_id,
        Inventory.is_transferable == is_transferable
    ).first()

    if not inv_slot or inv_slot.quantity < quantity:
        raise HTTPException(status_code=400, detail="Недостаточно предметов в инвентаре")

    inv_slot.quantity -= quantity
    if inv_slot.quantity == 0:
        db.delete(inv_slot)


def transfer_item(
    db: Session,
    from_user_id: str,
    to_user_id: str,
    item_id: str,
    quantity: int = 1
) -> None:
    if from_user_id == to_user_id:
        raise HTTPException(status_code=400, detail="Нельзя передать предмет самому себе")

    remove_item_from_inventory(db, from_user_id, item_id, quantity, is_transferable=True)
    add_item_to_inventory(db, to_user_id, item_id, quantity, is_transferable=True)


def record_history(
    db: Session,
    item_id: str,
    seller_id: Optional[str] = None,
    buyer_id: Optional[str] = None,
    quantity: int = 1,
) -> None:
    records = [
        History(
            item_id=item_id,
            seller_id=seller_id,
            buyer_id=buyer_id,
            amount=0,
        )
        for _ in range(quantity)
    ]
    db.add_all(records)
