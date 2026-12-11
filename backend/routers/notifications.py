from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func, update, delete, insert
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Notification, User, Message
from schemas import BaseResponse, StatusResponse, NotificationRead, NotificationBroadcast
from core.security import get_current_user, get_current_admin


router = APIRouter(prefix="/notifications", tags=["Notifications"])

@router.get("/", response_model=BaseResponse[NotificationRead])
def get_my_notifications(
    unread_only: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    base_query = select(Notification).where(Notification.user_id == current_user.id)

    if unread_only:
        base_query = base_query.where(Notification.has_read.is_(False))

    total = db.scalar(select(func.count()).select_from(base_query.subquery())) or 0

    items = db.scalars(base_query.order_by(Notification.date.desc(), Notification.id.desc())).all()

    return BaseResponse(total=total, items=items)


@router.get("/unread-count")
def get_unread_count(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, int]:
    count = db.scalar(
        select(func.count())
        .select_from(Notification)
        .where(
            Notification.user_id == current_user.id,
            Notification.has_read.is_(False),
        )
    ) or 0
    return {"unread_count": count}


@router.patch("/read-all", response_model=StatusResponse)
def mark_all_as_read(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = (
        update(Notification)
        .where(
            Notification.user_id == current_user.id,
            Notification.has_read.is_(False),
        )
        .values(has_read=True)
    )
    result = db.execute(stmt)
    db.commit()
    return StatusResponse(detail=f"Прочитано уведомлений: {result.rowcount}")


@router.delete("", response_model=StatusResponse)
def delete_my_notifications(
    unread_only: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = delete(Notification).where(Notification.user_id == current_user.id)

    if unread_only:
        stmt = stmt.where(Notification.has_read.is_(False))

    result = db.execute(stmt)
    db.commit()
    return StatusResponse(detail=f"Удалено уведомлений: {result.rowcount}")


@router.post(
    "/ADMIN/broadcast",
    response_model=StatusResponse,
    dependencies=[Depends(get_current_admin)]
)
def broadcast_notification(
    data: NotificationBroadcast,
    db: Session = Depends(get_db),
):
    template = db.scalar(select(Message).where(Message.id == data.message_id))
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Шаблон '{data.message_id}' не найден",
        )

    users = db.scalars(select(User.id)).all()
    if not users:
        return StatusResponse(detail="В базе нет пользователей для рассылки")

    payload = [
        {
            "user_id": uid,
            "message_id": data.message_id,
            "values": data.values,
            "has_read": False,
        }
        for uid in users
    ]

    db.execute(insert(Notification), payload)
    db.commit()

    return StatusResponse(detail=f"Уведомление отправлено пользователям: {len(users)}")


@router.delete("/{notification_id}", response_model=StatusResponse)
def delete_notification_by_id(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = delete(Notification).where(
        Notification.id == notification_id,
        Notification.user_id == current_user.id,
    )
    result = db.execute(stmt)
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Уведомление не найдено")

    db.commit()
    return StatusResponse(detail="Уведомление удалено")

