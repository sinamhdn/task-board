from datetime import timedelta
from typing import Annotated

from app.crud.users import UserCRUD
from app.schemas.users import TokenResponse, UserCreateRequest, UserPrivateResponse
from app.settings import settings
from app.utils.auth import create_access_token
from app.utils.db import AnnotatedAsyncDBSession, get_async_db_session
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="", tags=["users"])


@router.post("/login", response_model=TokenResponse)
async def login_user(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: AnnotatedAsyncDBSession,
):
    """Login user"""

    # Look up user by email (case-insensitive)
    # Note: OAuth2PasswordRequestForm uses "username" field, but we treat it as email
    user = await UserCRUD.authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"field": "server_error", "msg": "Incorrect email or password"},
            headers={"WWW-Authenticate": "Bearer"},
        )
    # Create access token with user id as subject
    access_token_expires = timedelta(minutes=settings.jwt_expire_delta_minutes)
    access_token = create_access_token(
        data={"sub": str(user.id)}, expiration_delta=access_token_expires
    )
    return TokenResponse(access_token=access_token, token_type="bearer")


@router.post(
    "/register", response_model=UserPrivateResponse, status_code=status.HTTP_201_CREATED
)
async def register_user(
    user_data: UserCreateRequest,
    db: AnnotatedAsyncDBSession,
):
    """Register a new user"""
    try:
        user = await UserCRUD.create_user(db, user_data)
        return user
        # return UserPrivateResponse(**user.model_dump())
        # return UserPrivateResponse.model_validate(user)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"field": "server_error", "msg": str(e)},
        )
