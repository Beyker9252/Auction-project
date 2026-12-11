import asyncio
from datetime import datetime, timedelta, timezone
from sqlalchemy import delete, select
from sqlalchemy.orm import Session
from typing import Optional

from app.database import SessionLocal
from app.models import Notification, Message
from config import NOTIFICATION_LIVETIME

# REGISTER_GIFT - собщение о получении подарка за регистрации (Получателю)
# PERIODIC_GIFT - получение периодического подарка (Получателю)
# USE_ITEM - использование предмета и получение другого предмета (Использователю)
# ADMIN_ADD_TO_INVENTORY - админ добавил айтем (Получателю)
# ADMIN_REMOVE_FROM_INVENTORY - админ удалил айтем (Терятелю)
# CLEAR_INVENTORY - админ очистил инвентарь (Очищенному)
# NEW_BIDDER - ваша ставка на лот была перебита (Ставочнику)
# ADMIN_CANCEL_LOT - админ отменил ваш лот (Отмененному)
# LOT_CANCELLED_BY_ADMIN - лот экстренно отменен, ставка возвращена (Ставочнику)
# LOT_PURCHASE_SELLER - ваш лот был выкуплен (Продавателю)
# LOT_PURCHASE_BUYER - вы купили лот (Получателю)
# LOT_EXPIRED - вы не смогли продать лот (Продавателю)

"""
/routers
-inventory
--use_inventory_item
--manage_user_inventory
--clear_user_inventory
-lots
--bid_on_lot
--buyout_auction_lot
--admin_force_cancel_lot
-users
--register_user
--claim_periodic_gift
"""

def create_notification(
    db: Session,
    user_id: str,
    message_id: str,
    values: Optional[dict[str, str | float | int]] = None,
) -> Optional[Notification]:
    template_exists = db.scalar(select(Message.id).where(Message.id == message_id))
    if not template_exists:
        return None

    notification = Notification(
        user_id=user_id,
        message_id=message_id,
        values=values,
    )
    db.add(notification)
    return notification


class NotificationService:
    @staticmethod
    def delete_old_notifications(days: int = NOTIFICATION_LIVETIME) -> int:
        cutoff_date = (datetime.now(timezone.utc) - timedelta(days=days)).replace(tzinfo=None)
        with SessionLocal() as db:
            stmt = delete(Notification).where(Notification.date < cutoff_date)
            result = db.execute(stmt)
            db.commit()
            return result.rowcount

    @classmethod
    async def periodic_cleanup(cls, days: int = NOTIFICATION_LIVETIME, interval_seconds: int = 86400) -> None:
        while True:
            await asyncio.to_thread(cls.delete_old_notifications, days)
            await asyncio.sleep(interval_seconds)
