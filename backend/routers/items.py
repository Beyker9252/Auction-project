import os
import shutil
import uuid
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status, Path, Query, UploadFile, File
from sqlalchemy import asc, desc, func, select
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.models import History, Item, ItemClass, Rarity, User
from config import DEFAULT_ICON_PATH, ICON_DIR, ID_PATTERN, ITEM_PRICE_CHART_LIMIT
from core.security import get_current_admin, get_current_user
from schemas import BaseResponse, ItemCreate, ItemFilterParams, ItemRead, ItemDetail, ItemShort, ItemUpdate#, PriceChartPoint
from services import item_service


router = APIRouter(prefix="/items", tags=["Items"])

ALLOWED_IMAGE_TYPES = {"image/png", "image/jpeg", "image/webp", "image/gif"}

@router.get(
    "/ADMIN/",
    response_model=BaseResponse[ItemRead],
    dependencies=[Depends(get_current_admin)]
)
def get_items(db: Annotated[Session, Depends(get_db)]):
    items = db.scalars(select(Item).order_by(Item.id)).all()
    return {
        "total": len(items),
        "items": items
    }


@router.get(
    "/filter",
    response_model=BaseResponse[ItemShort],
)
def filter_items(
    filters: Annotated[ItemFilterParams, Query()],
    db: Annotated[Session, Depends(get_db)],
):
    query = (
        select(Item)
        .outerjoin(Item.rarity)
        .outerjoin(Item.item_class)
        .options(joinedload(Item.rarity))
    )

    if filters.search:
        query = query.where(Item.name.ilike(f"%{filters.search}%"))

    if filters.rarity_ids:
        query = query.where(Item.rarity_id.in_(filters.rarity_ids))

    if filters.item_class_ids:
        query = query.where(Item.item_class_id.in_(filters.item_class_ids))

    if filters.group_ids:
        query = query.where(ItemClass.group_id.in_(filters.group_ids))

    order_fn = asc if filters.sort_order == "asc" else desc

    sort_order_map = {
        "name": [order_fn(func.lower(Item.name))],
        "rarity": [
            order_fn(Rarity.weight),
            asc(ItemClass.id),
            asc(func.lower(Item.name)),
        ],
        "item_class": [
            order_fn(ItemClass.id),
            asc(Rarity.weight),
            asc(func.lower(Item.name)),
        ],
    }

    query = query.order_by(*sort_order_map[filters.sort_by])
    items = db.scalars(query).unique().all()

    return {
        "total": len(items),
        "items": items,
    }


@router.get(
    "/ADMIN/{item_id}",
    response_model=ItemRead,
    dependencies=[Depends(get_current_admin)]
)
def get_item_by_id(
    item_id: Annotated[str, Path(pattern=ID_PATTERN)],
    db: Annotated[Session, Depends(get_db)]
):
    item = db.scalar(
        select(Item)
        .options(joinedload(Item.rarity), joinedload(Item.item_class))
        .where(Item.id == item_id)
    )
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Предмет с ID '{item_id}' не найден"
        )
    return item


@router.get(
    "/{item_id}/detail",
    response_model=ItemDetail,
)
def get_item_detail(
    item_id: Annotated[str, Path(pattern=ID_PATTERN)],
    db: Annotated[Session, Depends(get_db)]
):
    item = db.scalar(
        select(Item)
        .options(joinedload(Item.rarity), joinedload(Item.item_class))
        .where(Item.id == item_id)
    )
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Предмет с ID '{item_id}' не найден"
        )
    
    recent_history = db.scalars(
        select(History)
        .where(
            History.item_id == item_id,
            History.seller_id.is_not(None),
            History.buyer_id.is_not(None)
        )
        .order_by(desc(History.date), desc(History.id))
        .limit(ITEM_PRICE_CHART_LIMIT)
    ).all()

    price_history = list(reversed(recent_history))
    return ItemDetail(
        name=item.name,
        rarity=item.rarity,
        item_class=item.item_class,
        description=item.description,
        properties=item.properties,
        is_usable=item.is_usable,
        icon=item.icon,
        price_history=price_history
    )


@router.post(
    "/ADMIN/",
    response_model=ItemRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_admin)]
)
def create_item(
    item_data: ItemCreate,
    db: Annotated[Session, Depends(get_db)]
):
    rarity = db.scalar(select(Rarity).where(Rarity.id == item_data.rarity_id))
    if not rarity:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Редкость с ID '{item_data.rarity_id}' не найдена"
        )

    item_class = db.scalar(select(ItemClass).where(ItemClass.id == item_data.item_class_id))
    if not item_class:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Класс предмета с ID '{item_data.item_class_id}' не найден"
        )

    new_item = item_service.create_item(db=db, item_in=item_data)

    return db.scalar(
        select(Item)
        .options(joinedload(Item.rarity), joinedload(Item.item_class))
        .where(Item.id == new_item.id)
    )


@router.patch(
    "/ADMIN/{item_id}",
    response_model=ItemRead,
    dependencies=[Depends(get_current_admin)]
)
def update_item(
    item_id: Annotated[str, Path(pattern=ID_PATTERN)],
    item_data: ItemUpdate,
    db: Annotated[Session, Depends(get_db)]
):
    item = db.scalar(select(Item).where(Item.id == item_id))
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Предмет с ID '{item_id}' не найден"
        )

    update_dict = item_data.model_dump(exclude_unset=True)

    if "rarity_id" in update_dict:
        rarity = db.scalar(select(Rarity).where(Rarity.id == update_dict["rarity_id"]))
        if not rarity:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Редкость с ID '{update_dict['rarity_id']}' не найдена"
            )

    if "item_class_id" in update_dict:
        item_class = db.scalar(select(ItemClass).where(ItemClass.id == update_dict["item_class_id"]))
        if not item_class:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Класс предмета с ID '{update_dict['item_class_id']}' не найден"
            )
    updated_item = item_service.update_item(db=db, db_item=item, item_in=item_data)
    
    return db.scalar(
        select(Item)
        .options(joinedload(Item.rarity), joinedload(Item.item_class))
        .where(Item.id == item.id)
    )


@router.post(
    "/ADMIN/{item_id}/icon",
    response_model=ItemRead,
    dependencies=[Depends(get_current_admin)]
)
def upload_item_icon(
    item_id: Annotated[str, Path(pattern=ID_PATTERN)],
    file: Annotated[UploadFile, File()],
    db: Annotated[Session, Depends(get_db)]
):
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Недопустимый формат файла. Разрешены: PNG, JPEG, WEBP, GIF"
        )

    item = db.scalar(select(Item).where(Item.id == item_id))
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Предмет с ID '{item_id}' не найден"
        )

    os.makedirs(ICON_DIR, exist_ok=True)
    ext = os.path.splitext(file.filename or "")[1].lower() or ".png"
    filename = f"{item.id}_{uuid.uuid4().hex[:8]}{ext}"
    file_path = os.path.join(ICON_DIR, filename)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    if item.icon and item.icon != DEFAULT_ICON_PATH and os.path.exists(item.icon):
        try:
            os.remove(item.icon)
        except OSError:
            pass

    item.icon = file_path.replace("\\", "/")
    db.commit()
    db.refresh(item)

    return db.scalar(
        select(Item)
        .options(joinedload(Item.rarity), joinedload(Item.item_class))
        .where(Item.id == item.id)
    )


@router.delete(
    "/ADMIN/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(get_current_admin)]
)
def delete_item(
    item_id: Annotated[str, Path(pattern=ID_PATTERN)],
    db: Annotated[Session, Depends(get_db)]
):
    item = db.scalar(select(Item).where(Item.id == item_id))
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Предмет с ID '{item_id}' не найден"
        )

    icon_path = item.icon

    try:
        db.delete(item)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Нельзя удалить: запись используется в других таблицах"
        )

    if icon_path and icon_path != DEFAULT_ICON_PATH and os.path.exists(icon_path):
        try:
            os.remove(icon_path)
        except OSError:
            pass

    return None
