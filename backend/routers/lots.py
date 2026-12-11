from typing import Annotated, List
from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy import asc, desc, select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import History, Item, ItemClass, Lot, User
from config import ID_PATTERN, ITEM_PRICE_CHART_LIMIT, LotStatus
from core.security import get_current_admin, get_current_user
from schemas import ItemDetail, LotBid, LotCreate, LotDetail, LotFilterParams, LotShort
from services.auction import admin_cancel_lot, buyout_lot, cancel_lot, create_lot, get_utc_now, place_bid
from services.notification_service import create_notification


router = APIRouter(prefix="/lots", tags=["Lots"])

@router.get("", response_model=List[LotShort])
def get_active_lots(
    filters: Annotated[LotFilterParams, Query()],
    db: Annotated[Session, Depends(get_db)],
):
    now = get_utc_now()
    query = (
        select(Lot)
        .join(Lot.item)
        .options(
            joinedload(Lot.item).joinedload(Item.rarity),
            joinedload(Lot.seller)
        )
        .where(
            Lot.status == LotStatus.ACTIVE,
            Lot.date > now,
        )
    )


    if filters.search:
        query = query.where(Item.name.ilike(f"%{filters.search}%"))

    if filters.rarity_ids:
        query = query.where(Item.rarity_id.in_(filters.rarity_ids))

    if filters.item_class_ids:
        query = query.where(Item.item_class_id.in_(filters.item_class_ids))

    if filters.group_ids:
        query = query.join(Item.item_class).where(ItemClass.group_id.in_(filters.group_ids))

    sort_column_map = {
        "name": Item.name,
        "date": Lot.date,
        "bid_price": Lot.bid_price,
        "buyout_price": Lot.buyout_price,
    }
    sort_col = sort_column_map[filters.sort_by]
    order_fn = asc if filters.sort_order == "asc" else desc

    query = query.order_by(order_fn(sort_col), desc(Lot.id))
    return db.scalars(query).unique().all()


@router.get("/me", response_model=List[LotShort])
def get_my_active_lots(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    now = get_utc_now()
    rows = (
        db.scalars(
            select(Lot)
            .options(
                joinedload(Lot.item).joinedload(Item.rarity),
                joinedload(Lot.seller)
            )
            .where(
                Lot.seller_id == current_user.id,
                Lot.status == LotStatus.ACTIVE,
                Lot.date > now,
            )
            .order_by(desc(Lot.id))
        )
        .unique()
        .all()
    )
    return rows


@router.get("/user/{user_id}", response_model=List[LotShort])
def get_user_active_lots(
    user_id: Annotated[str, Path(pattern=ID_PATTERN)],
    db: Annotated[Session, Depends(get_db)],
):
    if not db.scalar(select(User.id).where(User.id == user_id)):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Пользователь с ID '{user_id}' не найден",
        )

    now = get_utc_now()
    rows = (
        db.scalars(
            select(Lot)
            .options(
                joinedload(Lot.item).joinedload(Item.rarity),
                joinedload(Lot.seller)
            )
            .where(
                Lot.seller_id == user_id,
                Lot.status == LotStatus.ACTIVE,
                Lot.date > now,
            )
            .order_by(desc(Lot.id))
        )
        .unique()
        .all()
    )
    return rows


@router.get("/{lot_id}", response_model=LotDetail)
def get_lot_detail(
    lot_id: Annotated[int, Path(ge=1)],
    db: Annotated[Session, Depends(get_db)],
):
    lot = db.scalar(
        select(Lot)
        .options(
            joinedload(Lot.item).joinedload(Item.rarity),
            joinedload(Lot.item).joinedload(Item.item_class),
            joinedload(Lot.seller),
        )
        .where(Lot.id == lot_id)
    )
    if not lot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Лот с ID '{lot_id}' не найден",
        )

    recent_history = db.scalars(
        select(History)
        .where(
            History.item_id == lot.item_id,
            History.seller_id.is_not(None),
            History.buyer_id.is_not(None),
        )
        .order_by(desc(History.date), desc(History.id))
        .limit(ITEM_PRICE_CHART_LIMIT)
    ).all()

    item_detail = ItemDetail(
        name=lot.item.name,
        rarity=lot.item.rarity,
        item_class=lot.item.item_class,
        description=lot.item.description,
        properties=lot.item.properties,
        is_usable=lot.item.is_usable,
        icon=lot.item.icon,
        price_history=list(reversed(recent_history)),
    )
    return LotDetail(
        id=lot.id,
        item=item_detail,
        seller=lot.seller,
        bidder_id=lot.bidder_id,
        date=lot.date,
        bid_price=lot.bid_price,
        buyout_price=lot.buyout_price
    )


@router.post(
    "",
    response_model=LotShort,
    status_code=status.HTTP_201_CREATED,
)
def create_auction_lot(
    payload: LotCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    lot = create_lot(
        db=db,
        seller_id=current_user.id,
        inventory_id=payload.inventory_id,
        duration_hours=payload.duration_hours.value,
        bid_price=payload.bid_price,
        buyout_price=payload.buyout_price,
    )
    return db.scalar(
        select(Lot)
        .options(joinedload(Lot.item).joinedload(Item.rarity))
        .where(Lot.id == lot.id)
    )


@router.post("/{lot_id}/bid", status_code=status.HTTP_200_OK)
def bid_on_lot(
    lot_id: Annotated[int, Path(ge=1)],
    payload: LotBid,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    lot = place_bid(
        db=db,
        lot_id=lot_id,
        bidder_id=current_user.id,
        amount=payload.bid_amount,
    )
    if lot.status == LotStatus.SOLD:
        return {"detail": "Лот успешно выкуплен по цене выкупа"}
    return {"detail": f"Ставка {lot.bid_price} успешно принята"}


@router.post("/{lot_id}/buyout", status_code=status.HTTP_200_OK)
def buyout_auction_lot(
    lot_id: Annotated[int, Path(ge=1)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    buyout_lot(
        db=db,
        lot_id=lot_id,
        buyer_id=current_user.id,
    )
    return {"detail": "Лот успешно выкуплен"}


@router.delete("/{lot_id}", status_code=status.HTTP_200_OK)
def cancel_own_lot(
    lot_id: Annotated[int, Path(ge=1)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    cancel_lot(
        db=db,
        lot_id=lot_id,
        seller_id=current_user.id,
    )
    return {"detail": "Лот успешно отменён, предмет возвращён в инвентарь"}


@router.patch(
    "/ADMIN/{lot_id}/cancel",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(get_current_admin)],
)
def admin_force_cancel_lot(
    lot_id: Annotated[int, Path(ge=1)],
    db: Annotated[Session, Depends(get_db)],
):
    admin_cancel_lot(db=db, lot_id=lot_id)
    return {"detail": "Лот принудительно отменён администратором"}

