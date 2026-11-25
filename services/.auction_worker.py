def process_expired_lots(): # Мониторинг существующиъ лотов
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        # Поиск всех истекших активных лотов
        expired_ids = [
            row[0] for row in db.query(Lot.id)
            .filter(Lot.status == LotStatus.ACTIVE, Lot.date <= now)
            .all()
        ]
        db.commit()

        for lot_id in expired_ids:
            db.execute(text("BEGIN IMMEDIATE"))
            lot = db.query(Lot).filter(Lot.id == lot_id, Lot.status == LotStatus.ACTIVE).first()
            if not lot:
                db.rollback()
                continue

            # Сценарий А: Есть хотя бы одна ставка - есть покупатель
            if lot.bidder_id is not None and lot.bid_price is not None:
                lot.status = LotStatus.SOLD
                # Продавец получает 95% от ставки
                seller_profile = db.query(Profile).filter(Profile.user_id == lot.seller_id).first()
                seller_profile.balance += int(lot.bid_price * 0.95)

                # Покупатель получает предмет
                inv_slot = db.query(Inventory).filter(
                    Inventory.user_id == lot.bidder_id,
                    Inventory.item_id == lot.item_id,
                    Inventory.is_transferable == True
                ).first()
                if inv_slot:
                    inv_slot.quantity += 1
                else:
                    db.add(Inventory(user_id=lot.bidder_id, item_id=lot.item_id, is_transferable=True, quantity=1))

                # Создать запись в истории
                db.add(History(
                    item_id=lot.item_id,
                    seller_id=lot.seller_id,
                    buyer_id=lot.bidder_id,
                    date=now,
                    amount=lot.bid_price
                ))

            # Сценарий Б: Никто не сделал ставок
            else:
                lot.status = LotStatus.CANCELLED
                # Вернуть предмет продавцу
