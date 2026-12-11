import os
import shutil
import uuid
from datetime import datetime, timedelta, timezone
from typing import Annotated
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.security import get_current_user
from app.database import get_db
from app.models import Profile, User
from schemas import ProfileUpdate, ProfileRead
from config import DEFAULT_AVATAR_PATH, GIFT_COOLDOWN, AVATAR_DIR


router = APIRouter(prefix="/profiles", tags=["Profiles"])

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
"""
@router.get("/{user_id}", response_model=ProfileRead)
def get_profile_by_id(user_id: str, db: Annotated[Session, Depends(get_db)]):
    profile = db.scalar(select(Profile).where(Profile.user_id == user_id))
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Профиль пользователя не найден"
        )
    return profile
"""

@router.patch("/me", response_model=ProfileRead)
def update_my_profile(
    profile_data: ProfileUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)]
):
    profile = current_user.profile

    update_dict = profile_data.model_dump(exclude_unset=True)
    for key, value in update_dict.items():
        setattr(profile, key, value)

    db.commit()
    db.refresh(profile)
    return profile


@router.post("/me/avatar", response_model=ProfileRead)
def upload_avatar(
    file: Annotated[UploadFile, File(...)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)]
):
    ext = file.filename.rsplit(".", 1)[-1].lower() if file.filename and "." in file.filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Недопустимый формат. Разрешены: {', '.join(ALLOWED_EXTENSIONS)}"
        )

    os.makedirs(AVATAR_DIR, exist_ok=True)
    filename = f"{current_user.id}_{uuid.uuid4().hex[:8]}.{ext}"
    file_path = os.path.join(AVATAR_DIR, filename)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    profile = current_user.profile
    old_avatar = profile.avatar

    if old_avatar and old_avatar != DEFAULT_AVATAR_PATH and os.path.exists(old_avatar):
        try:
            os.remove(old_avatar)
        except OSError:
            pass

    profile.avatar = file_path.replace("\\", "/")
    db.commit()
    db.refresh(profile)
    return profile


@router.delete("/me/avatar", response_model=ProfileRead)
def delete_avatar(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    profile = current_user.profile
    old_avatar = profile.avatar

    if old_avatar and old_avatar != DEFAULT_AVATAR_PATH and os.path.exists(old_avatar):
        try:
            os.remove(old_avatar)
        except OSError:
            pass

    profile.avatar = DEFAULT_AVATAR_PATH.replace("\\", "/")
    db.commit()
    db.refresh(profile)
    return profile
