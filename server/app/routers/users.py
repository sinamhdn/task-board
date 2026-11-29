import logging
from typing import Annotated, List

from app.crud.users import UserCRUD
from app.schemas.users import (
    UserPrivateResponse,
    UserPublicResponse,
    UserUpdateRequest,
)
from app.settings import settings
from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from fastapi.responses import Response
from PIL import UnidentifiedImageError
from sqlalchemy import select
from starlette.concurrency import run_in_threadpool

from ..models.users import User
from ..utils.auth import (
    AnnotatedCurrentUser,
    AnnotatedOauth2Scheme,
    add_token_to_blacklist,
    oath2_scheme,
)
from ..utils.db import AnnotatedAsyncDBSession
from ..utils.file import delete_profile_image, save_profile_image_bytes

router = APIRouter(prefix="", tags=["users"])
logger = logging.getLogger(f"users utilities logger: filename -> {__name__}")


@router.get("/me", response_model=UserPrivateResponse)
async def get_current_user(current_user: AnnotatedCurrentUser):
    return current_user


@router.patch("/me", response_model=UserPrivateResponse)
async def update_current_user(
    user_data: UserUpdateRequest,
    current_user: AnnotatedCurrentUser,
    db: AnnotatedAsyncDBSession,
):
    """Update user"""
    user = UserCRUD.get_user_by_id(db, current_user.id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"field": "server_error", "msg": "User not found."},
        )
    user = await UserCRUD.update_user(db, current_user, user_data)
    return user


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_current_user(
    token: AnnotatedOauth2Scheme,
    current_user: AnnotatedCurrentUser,
    db: AnnotatedAsyncDBSession,
):
    """Delete user"""
    user = await UserCRUD.get_user_by_id(db, current_user.id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"field": "server_error", "msg": "User not found."},
        )
    await UserCRUD.delete_user(db, current_user)
    add_token_to_blacklist(token)
    return Response(
        status_code=status.HTTP_204_NO_CONTENT,
        headers={
            "X-Logout-Required": "true",
            "X-Message": "User deleted successfully. Please log in again.",
        },
    )


@router.get("", response_model=List[UserPublicResponse])
async def get_all_users(
    db: AnnotatedAsyncDBSession,
    skip: int = 0,
    limit: int = 100,
    order: str = "updated_at",
):
    """Get all users (admin only)"""
    users = await UserCRUD.get_users(db, skip=skip, limit=limit, order=order)
    return users


@router.get("/{user_id}", response_model=UserPublicResponse)
async def get_user(user_id: int, db: AnnotatedAsyncDBSession):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalars().first()
    if user:
        return user
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail={"field": "server_error", "msg": "User not found."},
    )


@router.patch("/{user_id}", response_model=UserPublicResponse)
async def update_user(
    user_id: int,
    user_update_data: UserUpdateRequest,
    current_user: AnnotatedCurrentUser,
    db: AnnotatedAsyncDBSession,
):

    # Log the incoming data for debugging
    logger.info(f"received update for user {user_id}: {user_update_data}")
    logger.info("update data type: ", type(user_update_data))

    if user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "field": "server_error",
                "msg": "Not authorized to update this user.",
            },
        )
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalars().first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"field": "server_error", "msg": "User not found."},
        )
    user = await UserCRUD.update_user(db, user, user_update_data)
    return user


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: int,
    current_user: AnnotatedCurrentUser,
    token: AnnotatedOauth2Scheme,  # Add this line
    db: AnnotatedAsyncDBSession,
):
    if user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "field": "server_error",
                "msg": "Not authorized to delete this user.",
            },
        )

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalars().first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"field": "server_error", "msg": "User not found."},
        )
    await UserCRUD.delete_user(db, user)

    # Blacklist the current token
    add_token_to_blacklist(token)

    # Return 204 No Content with a header that tells the client to logout
    # Note: You can't return a body with 204, but you can add headers
    return Response(
        status_code=status.HTTP_204_NO_CONTENT,
        headers={
            "X-Logout-Required": "true",
            "X-Message": "User deleted successfully. Please log in again.",
        },
    )


@router.patch("/{user_id}/profile", response_model=UserPrivateResponse)
async def upload_profile_picture(
    user_id: int,
    file: UploadFile,
    current_user: AnnotatedCurrentUser,
    db: AnnotatedAsyncDBSession,
):
    if user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "field": "server_error",
                "msg": "Not authorized to update this user's picture",
            },
        )
    content = await file.read()
    if len(content) > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "field": "server_error",
                "msg": f"File too large, Maximum size is {settings.max_upload_size_bytes // (1024*1024)}MB",
            },
        )
    try:
        # because we use async database call and async functions we need to offload image processing to a thread pool because it is a cpu heavy work
        new_filename = await run_in_threadpool(save_profile_image_bytes, content)
    except UnidentifiedImageError as err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "field": "server_error",
                "msg": f"Invalid image file, Please upload a valid image (JPEG, PNG, GIF, WebP)",
            },
        ) from err
    old_filename = current_user.image_file
    current_user.image_file = new_filename
    await db.commit()
    await db.refresh(current_user)
    if old_filename:
        delete_profile_image(old_filename)
    return current_user


@router.delete("/{user_id}/profile", response_model=UserPrivateResponse)
async def delete_profile_picture(
    user_id: int,
    file: UploadFile,
    current_user: AnnotatedCurrentUser,
    db: AnnotatedAsyncDBSession,
):
    if user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "field": "server_error",
                "msg": "Not authorized to delete this user's picture",
            },
        )
    old_filename = current_user.image_file
    if old_filename is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "field": "server_error",
                "msg": "No profile picture to delete",
            },
        )
    current_user.image_file = None
    await db.commit()
    await db.refresh(current_user)
    delete_profile_image(old_filename)
    return current_user
