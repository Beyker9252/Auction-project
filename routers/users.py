from datetime import datetime, timedelta, timezone
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, Profile, Item, Inventory
from config import ItemType, GIFT_COOLDOWN
from schemas import UserCreate, UserLogin, UserRead, UserMe, Token, StatusResponse
from core.security import get_password_hash, verify_password, create_access_token, get_current_user


router = APIRouter(prefix="/users", tags=["Users"])

def _add_item_to_inventory(db: Session, user_id: str, item_id: str, quantity: int, is_transferable: bool = True):
    slot = db.scalar(
        select(Inventory).where(
            Inventory.user_id == user_id,
            Inventory.item_id == item_id,
            Inventory.is_transferable == is_transferable,
        )
    )
    if slot:
        slot.quantity += quantity
    else:
        db.add(
            Inventory(
                user_id=user_id,
                item_id=item_id,
                is_transferable=is_transferable,
                quantity=quantity,
            )
        )


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register_user(user_in: UserCreate, db: Annotated[Session, Depends(get_db)]):
    existing_user = db.scalar(select(User).where(User.username == user_in.username))
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пользователь с таким именем уже существует",
        )

    new_user = User(
        username=user_in.username,
        password_hash=get_password_hash(user_in.password),
        profile=Profile(),
    )
    db.add(new_user)
    db.flush()

    # Cтартовый подарок: 4 кейса с предметом, 4 кейса с валютой, 1 купон
    item_case = db.scalar(select(Item).where(Item.item_type == ItemType.ITEM_CASE))
    currency_case = db.scalar(select(Item).where(Item.item_type == ItemType.CURRENCY_CASE))
    coupon = db.scalar(select(Item).where(Item.item_type == ItemType.CURRENCY_COUPON))

    if item_case:
        _add_item_to_inventory(db, new_user.id, item_case.id, quantity=4, is_transferable=False)
    if currency_case:
        _add_item_to_inventory(db, new_user.id, currency_case.id, quantity=4, is_transferable=False)
    if coupon:
        _add_item_to_inventory(db, new_user.id, coupon.id, quantity=1, is_transferable=False)

    db.commit()
    db.refresh(new_user)
    return new_user


@router.post("/login", response_model=Token)
def login_user(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[Session, Depends(get_db)],
):
    user = db.scalar(select(User).where(User.username == form_data.username))
    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный логин или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(data={"sub": str(user.id)})
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/me", response_model=UserMe)
def get_me(current_user: Annotated[User, Depends(get_current_user)]):
    return current_user


@router.post("/me/gift", response_model=StatusResponse)
def claim_periodic_gift(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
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
                detail=f"Подарок будет доступен через {remaining} мин.",
            )

    item_case = db.scalar(select(Item).where(Item.item_type == ItemType.ITEM_CASE))
    currency_case = db.scalar(select(Item).where(Item.item_type == ItemType.CURRENCY_CASE))

    if not item_case or not currency_case:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="В справочнике не настроены базовые кейсы для подарков",
        )

    _add_item_to_inventory(db, current_user.id, item_case.id, quantity=1, is_transferable=False)
    _add_item_to_inventory(db, current_user.id, currency_case.id, quantity=1, is_transferable=False)
    current_user.last_gift = now

    db.commit()
    return {"status": "ok", "detail": "Вы получили 1 кейс с предметом и 1 кейс с валютой!"}

@router.get("/{user_id}", response_model=UserRead)
def get_user_by_id(user_id: str, db: Annotated[Session, Depends(get_db)]):
    user = db.scalar(select(User).where(User.id == user_id))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден",
        )
    return user
