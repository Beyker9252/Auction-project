import asyncio
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Lot, Profile, History
from config import LotStatus, BACKGROUND_WORKER_COOLDOWN
from services.transfer_item import add_item_to_inventory


def get_utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _start_immediate_transaction(db: Session) -> None:
    if db.in_transaction():
        db.commit()
    db.execute(text("BEGIN IMMEDIATE"))


def buyout_lot(db: Session, lot_id: int, buyer_id: str) -> Lot:
    _start_immediate_transaction(db)
    try:
        lot = db.query(Lot).filter(Lot.id == lot_id).first()
        if not lot or lot.status != LotStatus.ACTIVE:
            raise HTTPException(status_code=400, detail="Лот больше недоступен!")

        now = get_utc_now()
        if lot.date <= now:
            raise HTTPException(status_code=400, detail="Время лота истекло")

        if lot.buyout_price is None:
            raise HTTPException(status_code=400, detail="Этот лот торгуется только по ставкам")

        if lot.seller_id == buyer_id:
            raise HTTPException(status_code=400, detail="Нельзя выкупить свой лот")

        buyer_profile = db.query(Profile).filter(Profile.user_id == buyer_id).first()
        if buyer_profile.balance < lot.buyout_price:
            raise HTTPException(status_code=400, detail="Недостаточно средств")

        # Если была активная ставка от другого игрока - вернуть удерживаемую сумму
        if lot.bidder_id is not None and lot.bid_price is not None:
            prev_bidder = db.query(Profile).filter(Profile.user_id == lot.bidder_id).first()
            prev_bidder.balance += lot.bid_price

        # Успешная покупка - списать средства у покупателя и начислить 95% от суммы продавцу
        buyer_profile.balance -= lot.buyout_price
        seller_payout = int(lot.buyout_price * 0.95)

        seller_profile = db.query(Profile).filter(Profile.user_id == lot.seller_id).first()
        seller_profile.balance += seller_payout

        lot.status = LotStatus.SOLD
        lot.bidder_id = buyer_id

        add_item_to_inventory(db, user_id=buyer_id, item_id=lot.item_id, quantity=1, is_transferable=True)

        db.add(History(
            item_id=lot.item_id,
            seller_id=lot.seller_id,
            buyer_id=buyer_id,
            date=now,
            amount=lot.buyout_price
        ))

        db.commit()
        db.refresh(lot)
        return lot
    except Exception:
        db.rollback()
        raise


def place_bid(db: Session, lot_id: int, bidder_id: str, amount: int) -> Lot:
    # Если ставка равна цене выкупа - моментальный выкуп
    lot_check = db.query(Lot).filter(Lot.id == lot_id).first()
    if lot_check and lot_check.buyout_price is not None and amount == lot_check.buyout_price:
        return buyout_lot(db, lot_id, bidder_id)

    _start_immediate_transaction(db)
    try:
        lot = db.query(Lot).filter(Lot.id == lot_id).first()
        if not lot or lot.status != LotStatus.ACTIVE:
            raise HTTPException(status_code=400, detail="Лот больше недоступен!")

        now = get_utc_now()
        if lot.date <= now:
            raise HTTPException(status_code=400, detail="Время лота истекло")

        if lot.seller_id == bidder_id:
            raise HTTPException(status_code=400, detail="Нельзя делать ставку на собственный лот")

        if lot.bid_price is None:
            raise HTTPException(status_code=400, detail="Этот лот торгуется только по выкупу")

        # Проверка размера ставки
        if lot.bidder_id is None:
            if amount < lot.bid_price:
                raise HTTPException(status_code=400, detail="Слишком низкая ставка")
        else:
            if amount <= lot.bid_price:
                raise HTTPException(status_code=400, detail="Слишком низкая ставка")

        if lot.buyout_price is not None and amount > lot.buyout_price:
            raise HTTPException(status_code=400, detail="Ставка не может превышать цену выкупа")

        bidder_profile = db.query(Profile).filter(Profile.user_id == bidder_id).first()

        # Если юзер перебивает сам себя, списывается только разница
        required_balance = amount - lot.bid_price if lot.bidder_id == bidder_id else amount
        if bidder_profile.balance < required_balance:
            raise HTTPException(status_code=400, detail="Недостаточно средств")

        # Вернуть ставку предыдущему лидеру
        if lot.bidder_id is not None and lot.bidder_id != bidder_id:
            prev_bidder = db.query(Profile).filter(Profile.user_id == lot.bidder_id).first()
            prev_bidder.balance += lot.bid_price

        # Снять средства у нового лидера на удержание
        bidder_profile.balance -= required_balance
        lot.bid_price = amount
        lot.bidder_id = bidder_id

        # Продлить лот еще на 30с если осталось меньше 30с
        if (lot.date - now).total_seconds() <= 30:
            lot.date += timedelta(seconds=30)

        db.commit()
        db.refresh(lot)
        return lot
    except Exception:
        db.rollback()
        raise


def cancel_lot(db: Session, lot_id: int, seller_id: str) -> Lot:
    _start_immediate_transaction(db)
    try:
        lot = db.query(Lot).filter(Lot.id == lot_id).first()
        if not lot or lot.status != LotStatus.ACTIVE:
            raise HTTPException(status_code=400, detail="Лот не найден или уже завершен")

        if lot.seller_id != seller_id:
            raise HTTPException(status_code=403, detail="Вы не владелец этого лота")

        if lot.bidder_id is not None:
            raise HTTPException(status_code=400, detail="Нельзя отменить лот, на который уже сделана ставка")

        lot.status = LotStatus.CANCELLED
        add_item_to_inventory(db, user_id=seller_id, item_id=lot.item_id, quantity=1, is_transferable=True)

        db.commit()
        db.refresh(lot)
        return lot
    except Exception:
        db.rollback()
        raise


def process_expired_lots(db: Session) -> None:
    # Обработка истекших активных лотов
    now = get_utc_now()
    expired_lots = db.query(Lot).filter(
        Lot.status == LotStatus.ACTIVE,
        Lot.date <= now
    ).all()

    if not expired_lots:
        return

    _start_immediate_transaction(db)
    try:
        for lot in expired_lots:
            db.refresh(lot)
            if lot.status != LotStatus.ACTIVE:
                continue

            if lot.bidder_id is not None:
                # Продажа по последней ставке
                lot.status = LotStatus.SOLD
                seller_payout = int(lot.bid_price * 0.95)
                seller_profile = db.query(Profile).filter(Profile.user_id == lot.seller_id).first()
                seller_profile.balance += seller_payout
                add_item_to_inventory(db, user_id=lot.bidder_id, item_id=lot.item_id, quantity=1, is_transferable=True)

                db.add(History(
                    item_id=lot.item_id,
                    seller_id=lot.seller_id,
                    buyer_id=lot.bidder_id,
                    date=now,
                    amount=lot.bid_price
                ))
            else:
                # Ставок не было - возврат предмета продавцу
                lot.status = LotStatus.CANCELLED
                add_item_to_inventory(db, user_id=lot.seller_id, item_id=lot.item_id, quantity=1, is_transferable=True)

        db.commit()
    except Exception:
        db.rollback()
        raise


async def auction_background_worker():
    # Проверка активных лотов каждые 5 секунд
    while True:
        try:
            def _run_check():
                with SessionLocal() as db:
                    process_expired_lots(db)

            await asyncio.to_thread(_run_check)
        except Exception as e:
            print(f"[Auction Worker Error]: {e}")

        await asyncio.sleep(BACKGROUND_WORKER_COOLDOWN)
