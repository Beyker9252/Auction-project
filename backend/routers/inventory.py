from typing import Annotated, List
from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy import delete, desc, select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import History, Inventory, Item, User
from config import ID_PATTERN, ITEM_PRICE_CHART_LIMIT
from core.security import get_current_user, get_current_admin
from schemas import InventorySlot, InventorySlotDetail, InventoryManageRequest, SlotTransferableUpdate, ItemDetail, UseItemResponse
from services.transfer_item import add_item_to_inventory, remove_item_from_inventory, record_history
from services.item_service import use_inventory_slot
from services.notification_service import create_notification


router = APIRouter(prefix="/inventory", tags=["Inventory"])

def _expand_inventory(rows: list[Inventory]) -> list[Inventory]:
    result = []
    for row in rows:
        result.extend([row] * row.quantity)
    return result


@router.get("/me", response_model=List[InventorySlot])
def get_my_inventory(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)]
):
    rows = (
        db.query(Inventory)
        .options(joinedload(Inventory.item).joinedload(Item.rarity))
        .filter(Inventory.user_id == current_user.id)
        .all()
    )
    return _expand_inventory(rows)


@router.get("/{user_id}", response_model=List[InventorySlot])
def get_user_inventory(user_id: str, db: Session = Depends(get_db)):
    rows = (
        db.query(Inventory)
        .options(joinedload(Inventory.item).joinedload(Item.rarity))
        .filter(Inventory.user_id == user_id)
        .all()
    )
    return _expand_inventory(rows)


@router.get("/slot/{slot_id}", response_model=InventorySlotDetail)
def get_inventory_slot_detail(
    slot_id: Annotated[int, Path(ge=1)],
    db: Annotated[Session, Depends(get_db)]
):
    slot = db.scalar(
        select(Inventory)
        .options(
            joinedload(Inventory.item).joinedload(Item.rarity),
            joinedload(Inventory.item).joinedload(Item.item_class),
        )
        .where(Inventory.id == slot_id)
    )
    if not slot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Слот инвентаря с ID '{slot_id}' не найден"
        )
    recent_history = db.scalars(
        select(History)
        .where(
            History.item_id == slot.item_id,
            History.seller_id.is_not(None),
            History.buyer_id.is_not(None)
        )
        .order_by(desc(History.date), desc(History.id))
        .limit(ITEM_PRICE_CHART_LIMIT)
    ).all()

    item_detail = ItemDetail(
        name=slot.item.name,
        rarity=slot.item.rarity,
        item_class=slot.item.item_class,
        description=slot.item.description,
        properties=slot.item.properties,
        is_usable=slot.item.is_usable,
        icon=slot.item.icon,
        price_history=list(reversed(recent_history)),
    )

    return InventorySlotDetail(
        id=slot.id,
        is_transferable=slot.is_transferable,
        item=item_detail,
    )


@router.post(
    "/slot/{slot_id}/use",
    response_model=UseItemResponse,
    status_code=status.HTTP_200_OK,
)
def use_inventory_item(
    slot_id: Annotated[int, Path(ge=1, description="ID слота инвентаря")],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    slot = db.scalar(
        select(Inventory)
        .options(joinedload(Inventory.item).joinedload(Item.rarity))
        .where(Inventory.id == slot_id)
    )
    if not slot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Предмет в инвентаре не найден",
        )

    if slot.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Вы не можете использовать чужой предмет",
        )

    used_item_name = slot.item.name
    try:
        detail, dropped_item = use_inventory_slot(
            db=db,
            user=current_user,
            slot=slot,
        )
        if dropped_item:
            create_notification(
                db=db,
                user_id=current_user.id,
                message_id="USE_ITEM",
                values={
                    "item_name": used_item_name,
                    "new_item_name": dropped_item.name
                }
            )
        db.commit()
    except ValueError as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except HTTPException:
        db.rollback()
        raise

    return UseItemResponse(
        detail=detail,
        dropped_item=dropped_item,
    )


@router.post(
    "/ADMIN/manage",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(get_current_admin)],
)
def manage_user_inventory(
    payload: InventoryManageRequest,
    db: Annotated[Session, Depends(get_db)],
):
    if not db.scalar(select(User.id).where(User.id == payload.user_id)):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Пользователь с ID '{payload.user_id}' не найден",
        )

    item_name = db.scalar(select(Item.name).where(Item.id == payload.item_id))
    if not item_name:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Предмет с ID '{payload.item_id}' не найден",
        )

    try:
        if payload.action == "add":
            add_item_to_inventory(
                db=db,
                user_id=payload.user_id,
                item_id=payload.item_id,
                quantity=payload.quantity,
                is_transferable=payload.is_transferable,
            )
            record_history(
                db=db,
                item_id=payload.item_id,
                seller_id=None,
                buyer_id=payload.user_id,
                quantity=payload.quantity,
            )
            create_notification(
                db=db,
                user_id=payload.user_id,
                message_id="ADMIN_ADD_TO_INVENTORY",
                values={
                    "item_name": item_name,
                    "count": payload.quantity
                }
            )
            message = "Предмет успешно добавлен в инвентарь"
        else:
            remove_item_from_inventory(
                db=db,
                user_id=payload.user_id,
                item_id=payload.item_id,
                quantity=payload.quantity,
                is_transferable=payload.is_transferable,
            )
            record_history(
                db=db,
                item_id=payload.item_id,
                seller_id=payload.user_id,
                buyer_id=None,
                quantity=payload.quantity,
            )
            create_notification(
                db=db,
                user_id=payload.user_id,
                message_id="ADMIN_REMOVE_FROM_INVENTORY",
                values={
                    "item_name": item_name,
                    "count": payload.quantity
                }
            )
            message = "Предмет успешно удален из инвентаря"

        db.commit()
    except ValueError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except HTTPException:
        db.rollback()
        raise

    return {"detail": message}


@router.delete(
    "/ADMIN/{user_id}",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(get_current_admin)],
)
def clear_user_inventory(
    user_id: Annotated[str, Path(pattern=ID_PATTERN)],
    db: Annotated[Session, Depends(get_db)],
):
    user_exists = db.scalar(select(User.id).where(User.id == user_id))
    if not user_exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Пользователь с ID '{user_id}' не найден",
        )

    slots = db.scalars(
        select(Inventory).where(Inventory.user_id == user_id)
    ).all()

    for slot in slots:
        record_history(
            db=db,
            item_id=slot.item_id,
            seller_id=user_id,
            buyer_id=None,
            quantity=slot.quantity,
        )

    result = db.execute(
        delete(Inventory).where(Inventory.user_id == user_id)
    )
    if result.rowcount > 0:
        create_notification(
            db=db,
            user_id=user_id,
            message_id="CLEAR_INVENTORY",
            values={}
        )
    db.commit()

    return {
        "detail": f"Инвентарь пользователя '{user_id}' очищен",
        "deleted_slots": result.rowcount,
    }


@router.delete(
    "/slot/{slot_id}",
    status_code=status.HTTP_200_OK,
)
def drop_inventory_item(
    slot_id: Annotated[int, Path(ge=1, description="ID слота инвентаря")],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    slot = db.get(Inventory, slot_id)
    if not slot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Предмет в инвентаре не найден",
        )

    if slot.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Вы не можете выбросить чужой предмет",
        )

    record_history(
        db=db,
        item_id=slot.item_id,
        seller_id=current_user.id,
        buyer_id=None,
        quantity=1,
    )

    if slot.quantity > 1:
        slot.quantity -= 1
    else:
        db.delete(slot)

    db.commit()
    return {"detail": "Предмет успешно выброшен"}


@router.patch(
    "/ADMIN/slot/{slot_id}/transferable",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(get_current_admin)],
)
def update_slot_transferable(
    slot_id: Annotated[int, Path(ge=1, description="ID слота инвентаря")],
    payload: SlotTransferableUpdate,
    db: Annotated[Session, Depends(get_db)],
):
    slot = db.get(Inventory, slot_id)
    if not slot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Слот инвентаря не найден",
        )

    if slot.is_transferable == payload.is_transferable:
        return {"detail": "Статус уже установлен в это значение"}

    if slot.quantity < payload.quantity:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"В слоте недостаточно предметов (доступно: {slot.quantity})",
        )
    target_slot = db.scalar(
        select(Inventory).where(
            Inventory.user_id == slot.user_id,
            Inventory.item_id == slot.item_id,
            Inventory.is_transferable == payload.is_transferable,
        )
    )
    if target_slot:
        target_slot.quantity += payload.quantity
        if slot.quantity == payload.quantity:
            db.delete(slot)
        else:
            slot.quantity -= payload.quantity
    else:
        if slot.quantity == payload.quantity:
            slot.is_transferable = payload.is_transferable
        else:
            slot.quantity -= payload.quantity
            db.add(
                Inventory(
                    user_id=slot.user_id,
                    item_id=slot.item_id,
                    is_transferable=payload.is_transferable,
                    quantity=payload.quantity,
                )
            )

    db.commit()
    return {"detail": "Статус передаваемости успешно обновлен"}
