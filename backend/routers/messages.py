from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.models import Message
from schemas import BaseResponse, StatusResponse, MessageCreate, MessageRead, MessageUpdate
from core.security import get_current_admin


router = APIRouter(
    prefix="/messages",
    tags=["Messages"],
)

@router.get(
    "/ADMIN/",
    response_model=BaseResponse[MessageRead],
    dependencies=[Depends(get_current_admin)]
)
def get_messages(db: Session = Depends(get_db)):
    total = db.query(Message).count()
    items = db.query(Message).all()
    return BaseResponse(total=total, items=items)


@router.get(
    "/ADMIN/{message_id}",
    response_model=MessageRead,
    dependencies=[Depends(get_current_admin)]
)
def get_message_by_id(message_id: str, db: Session = Depends(get_db)):
    message = db.query(Message).filter(Message.id == message_id).first()
    if not message:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Шаблон не найден")
    return message


@router.post(
    "/ADMIN/",
    response_model=MessageRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_admin)]
)
def create_message(data: MessageCreate, db: Session = Depends(get_db)):
    existing = db.query(Message).filter(Message.id == data.id).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Шаблон с ID '{data.id}' уже существует",
        )

    new_message = Message(**data.model_dump())
    db.add(new_message)
    db.commit()
    db.refresh(new_message)
    return new_message


@router.patch(
    "/ADMIN/{message_id}",
    response_model=MessageRead,
    dependencies=[Depends(get_current_admin)]
)
def update_message(message_id: str, data: MessageUpdate, db: Session = Depends(get_db)):
    message = db.query(Message).filter(Message.id == message_id).first()
    if not message:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Шаблон не найден")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(message, key, value)

    db.commit()
    db.refresh(message)
    return message


@router.delete(
    "/ADMIN/{message_id}",
    response_model=StatusResponse,
    dependencies=[Depends(get_current_admin)]
)
def delete_message(message_id: str, db: Session = Depends(get_db)):
    message = db.query(Message).filter(Message.id == message_id).first()
    if not message:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Шаблон не найден")

    try:
        db.delete(message)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Нельзя удалить шаблон, так как на него ссылаются существующие уведомления",
        )

    return StatusResponse(detail=f"Шаблон '{message_id}' удален")
