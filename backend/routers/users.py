from datetime import datetime, timedelta, timezone
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status, Path
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.models import User, Profile, Item, History
from config import ItemType, GIFT_COOLDOWN, ID_PATTERN
from schemas import BaseResponse, UserCreate, UserLogin, UserRead, UserDetail, UserMe, UserAdminUpdate, Token, StatusResponse, BalanceManageRequest
from core.security import get_password_hash, verify_password, create_access_token, get_current_user, get_current_admin
from services.transfer_item import add_item_to_inventory, record_history
from services.notification_service import create_notification


router = APIRouter(prefix="/users", tags=["Users"])

def _get_random_case(db: Session, item_type: ItemType) -> Item | None:
    return db.scalar(
        select(Item)
        .where(Item.item_type == item_type)
        .order_by(func.random())
        .limit(1)
    )


def _get_starter_coupon(db: Session, target_amount: int = 100000) -> Item | None:
    coupons = db.scalars(
        select(Item).where(Item.item_type == ItemType.CURRENCY_COUPON)
    ).all()

    for coupon in coupons:
        if isinstance(coupon.properties, dict):
            try:
                if int(coupon.properties.get("amount", 0)) == target_amount:
                    return coupon
            except (ValueError, TypeError):
                continue
    return None


@router.get(
    "/ADMIN",
    response_model=BaseResponse[UserRead],
    dependencies=[Depends(get_current_admin)]
)
def get_users(db: Annotated[Session, Depends(get_db)]):
    users = db.scalars(select(User)).all()
    return {
        "total": len(users),
        "items": users
    }


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED
)
def register_user(
    user_in: UserCreate,
    db: Annotated[Session, Depends(get_db)]
):
    existing_user = db.scalar(select(User).where(User.username == user_in.username))
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пользователь с таким именем уже существует"
        )

    new_user = User(
        username=user_in.username,
        password_hash=get_password_hash(user_in.password),
        profile=Profile()
    )
    db.add(new_user)
    db.flush()

    item_case = _get_random_case(db, ItemType.ITEM_CASE)
    currency_case = _get_random_case(db, ItemType.CURRENCY_CASE)
    coupon = _get_starter_coupon(db, target_amount=100000)

    if item_case:
        add_item_to_inventory(db, new_user.id, item_case.id, quantity=4, is_transferable=True)
        record_history(db, buyer_id=new_user.id, item_id=item_case.id, quantity=4)

    if currency_case:
        add_item_to_inventory(db, new_user.id, currency_case.id, quantity=4, is_transferable=True)
        record_history(db, buyer_id=new_user.id, item_id=currency_case.id, quantity=4)

    if coupon:
        add_item_to_inventory(db, new_user.id, coupon.id, quantity=1, is_transferable=False)
        record_history(db, buyer_id=new_user.id, item_id=coupon.id, quantity=1)

    db.commit()
    db.refresh(new_user)

    if item_case and currency_case and coupon:
        create_notification(
            db=db,
            user_id=new_user.id,
            message_id="REGISTER_GIFT",
            values={}
        )
        db.commit()
    return new_user


@router.post(
    "/login",
    response_model=Token
)
def login_user(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[Session, Depends(get_db)]
):
    user = db.scalar(select(User).where(User.username == form_data.username))
    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный логин или пароль",
            headers={"WWW-Authenticate": "Bearer"}
        )

    access_token = create_access_token(data={"sub": str(user.id)})
    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


@router.get(
    "/me",
    response_model=UserMe,
)
def get_me(current_user: Annotated[User, Depends(get_current_user)]):
    return current_user


@router.post(
    "/me/gift",
    response_model=StatusResponse
)
def claim_periodic_gift(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)]
):
    now = datetime.now(timezone.utc)

    if current_user.last_gift is not None:
        last_gift = (
            current_user.last_gift.replace(tzinfo=timezone.utc)
            if current_user.last_gift.tzinfo is None
            else current_user.last_gift
        )
        next_available = last_gift + timedelta(hours=GIFT_COOLDOWN)
        if now < next_available:
            remaining = int((next_available - now).total_seconds() // 60)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Подарок будет доступен через {remaining} мин."
            )

    item_case = _get_random_case(db, ItemType.ITEM_CASE)
    currency_case = _get_random_case(db, ItemType.CURRENCY_CASE)

    if not item_case or not currency_case:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="В справочнике не настроены базовые кейсы для подарков"
        )

    add_item_to_inventory(db, current_user.id, item_case.id, quantity=1, is_transferable=True)
    record_history(db, buyer_id=current_user.id, item_id=item_case.id, quantity=1)
    add_item_to_inventory(db, current_user.id, currency_case.id, quantity=1, is_transferable=True)
    record_history(db, buyer_id=current_user.id, item_id=currency_case.id, quantity=1)
    
    current_user.last_gift = now.replace(tzinfo=None)

    create_notification(
        db=db,
        user_id=current_user.id,
        message_id="PERIODIC_GIFT",
        values={}
    )

    db.commit()
    return {
        "status": "ok",
        "detail": "Вы получили 1 кейс с предметом и 1 кейс с валютой!"
    }


@router.get(
    "/ADMIN/{user_id}",
    response_model=UserRead,
    dependencies=[Depends(get_current_admin)]
)
def get_user_by_id(
    user_id: Annotated[str, Path(pattern=ID_PATTERN)],
    db: Annotated[Session, Depends(get_db)]
):
    user = db.scalar(select(User).where(User.id == user_id))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Пользователь с ID '{user_id}' не найден"
        )
    return user

"""
@router.post(
    "/balance",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(get_current_admin)],
)
def manage_user_balance(
    payload: BalanceManageRequest,
    db: Annotated[Session, Depends(get_db)],
):
    target_user = db.scalar(select(User).where(User.id == payload.user_id))
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Пользователь с ID '{payload.user_id}' не найден",
        )

    if payload.action == "add":
        target_user.balance += payload.amount
        message = f"Баланс пополнен на {payload.amount}"
    else:
        if target_user.balance < payload.amount:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Недостаточно средств (текущий баланс: {target_user.balance})",
            )
        target_user.balance -= payload.amount
        message = f"С баланса списано {payload.amount}"

    db.commit()
    return {
        "detail": message,
        "balance": target_user.balance,
    }
"""

@router.get(
    "/{user_id}/detail",
    response_model=UserDetail
)
def get_user_detail(
    user_id: Annotated[str, Path(pattern=ID_PATTERN)],
    db: Annotated[Session, Depends(get_db)]
):
    user = db.scalar(select(User).where(User.id == user_id))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Пользователь с ID '{user_id}' не найден"
        )
    return user


@router.patch(
    "/ADMIN/{user_id}/admin",
    response_model=UserRead
)
def update_user(
    user_id: Annotated[str, Path(pattern=ID_PATTERN)],
    payload: UserAdminUpdate,
    current_admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)]
):
    target_user = db.scalar(select(User).where(User.id == user_id))
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Пользователь с ID '{user_id}' не найден"
        )

    if target_user.id == current_admin.id and not payload.is_admin:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Нельзя снять права администратора с самого себя"
        )

    if payload.balance is not None:
        target_user.balance = payload.balance

    target_user.is_admin = payload.is_admin
    db.commit()
    db.refresh(target_user)
    return target_user


@router.delete(
    "/ADMIN/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_user(
    user_id: Annotated[str, Path(pattern=ID_PATTERN)],
    current_admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)]
):
    target_user = db.scalar(select(User).where(User.id == user_id))
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Пользователь с ID '{user_id}' не найден"
        )

    if target_user.id == current_admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Нельзя удалить собственный аккаунт"
        )

    try:
        db.delete(target_user)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Нельзя удалить: запись используется в других таблицах"
        )

    return None
