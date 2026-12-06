# import uuid
from typing import List, Optional

from app.models.users import User
from app.schemas.users import UserCreateRequest, UserUpdateRequest
from app.utils.auth import set_password, verify_password
from app.utils.db import get_order_column
from app.utils.file import delete_profile_image
from fastapi import HTTPException, status
from pymysql import IntegrityError
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession


class UserCRUD:
    @staticmethod
    async def get_user_by_email(session: AsyncSession, email: str) -> Optional[User]:
        """Get user by email"""
        result = await session.execute(
            select(User).where(func.lower(User.email) == email.lower())
        )
        return result.scalars().first()

    @staticmethod
    async def get_user_by_id(session: AsyncSession, user_id: int) -> Optional[User]:
        """Get user by ID"""
        return await session.get(User, user_id)

    @staticmethod
    async def get_users(
        session: AsyncSession,
        order: str = "updated_at",
        skip: int = 0,
        limit: int = 100,
    ) -> List[User]:
        """Get all users with pagination"""
        result = await session.execute(
            select(User)
            .order_by(get_order_column(User, order))
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    @staticmethod
    async def create_user(session: AsyncSession, user_data: UserCreateRequest) -> User:
        """Create a new user with hashed password"""
        #     result = await db.execute(select(models.User).where(
        #         func.lower(models.User.username) == user.username.lower(),
        #     ),
        # )
        # existing_user = result.scalars().first()
        # if existing_user:
        #     raise HTTPException(
        #         status_code=status.HTTP_400_BAD_REQUEST,
        #         detail="Username already exists",
        #     )
        # Check if email exists
        existing = await session.execute(
            select(User).where(func.lower(User.email) == user_data.email.lower())
        )
        if existing.scalars().first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"field": "email", "msg": "Email already registered"},
            )

        # Create user
        new_user = User(
            email=user_data.email,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
        )
        set_password(new_user, user_data.password)

        session.add(new_user)
        try:
            await session.commit()
        except IntegrityError:
            await session.rollback()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"field": "email", "msg": "Email already registered"},
            )
        await session.refresh(new_user)
        return new_user

    # mutating value before raising leaves dirty code so we moved all mutation to later
    # @staticmethod
    # async def update_user(
    #     session: AsyncSession, user: User, user_data: UserUpdateRequest
    # ) -> User:
    #     """Update user information."""
    #     if user_data.email is not None and user_data.email != user.email:
    #         # Conflict check (case-insensitive), excluding the current user
    #         result = await session.execute(
    #             select(User).where(
    #                 func.lower(User.email) == user_data.email.lower(),
    #                 User.id != user.id,
    #             )
    #         )
    #         if result.scalars().first():
    #             raise HTTPException(
    #                 status_code=status.HTTP_400_BAD_REQUEST,
    #                 detail={"field": "email", "msg": "Email already registered"},
    #             )
    #         user.email = user_data.email
    #     # update user_image with a different endpoint
    #     # if user_data.image_file is not None:
    #     # user.image_file = user_data.image_file
    #     if user_data.first_name is not None:
    #         user.first_name = user_data.first_name
    #     if user_data.last_name is not None:
    #         user.last_name = user_data.last_name
    #     if user_data.oldpass and user_data.password and user_data.confirm:
    #         if not verify_password(user, user_data.oldpass):
    #             raise HTTPException(
    #                 status_code=status.HTTP_400_BAD_REQUEST,
    #                 detail={"field": "oldpass", "msg": "Old password is not correct"},
    #             )
    #         if user_data.password != user_data.confirm:
    #             raise HTTPException(
    #                 status_code=status.HTTP_400_BAD_REQUEST,
    #                 detail={"field": "oldpass", "msg": "Passwords doesnt match"},
    #             )
    #         set_password(user, password=user_data.password)
    #     try:
    #         await session.commit()
    #     except IntegrityError:
    #         # Handles the race where another request inserted the email first
    #         await session.rollback()
    #         raise HTTPException(
    #             status_code=status.HTTP_400_BAD_REQUEST,
    #             detail={"field": "email", "msg": "Email already registered"},
    #         )
    #     await session.refresh(user)
    #     return user

    @staticmethod
    async def update_user(
        session: AsyncSession, user: User, user_data: UserUpdateRequest
    ) -> User:
        """Update user information."""
        # ---- 1. Validate everything before mutating anything ----
        email_changing = user_data.email is not None and user_data.email != user.email
        if email_changing and user_data.email:
            result = await session.execute(
                select(User).where(
                    func.lower(User.email) == user_data.email.lower(),
                    User.id != user.id,
                )
            )
            if result.scalars().first():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={"field": "email", "msg": "Email already registered."},
                )
        password_changing = user_data.password is not None
        if password_changing:
            # Belt-and-braces if the schema validator is ever bypassed/removed
            if user_data.oldpass is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={"field": "oldpass", "msg": "Current password is required."},
                )
            # schema validator runs before this you may never need this
            if user_data.password != user_data.confirm:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail={
                        "field": "confirm",
                        "msg": "Passwords doesn't match",
                    },
                )
            if not verify_password(
                user=user, password=user_data.oldpass
            ):  # check arg order!
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={"field": "oldpass", "msg": "Old password is not correct."},
                )
            # password == confirm already guaranteed by model_validator
        # ---- 2. Apply changes ----
        if email_changing and user_data.email:
            user.email = user_data.email
        if user_data.first_name is not None:
            user.first_name = user_data.first_name
        if user_data.last_name is not None:
            user.last_name = user_data.last_name
        if password_changing and user_data.password:
            set_password(user, password=user_data.password)
        # ---- 3. Commit ----
        try:
            await session.commit()
        except IntegrityError:
            await session.rollback()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"field": "email", "msg": "Email already registered"},
            )

        await session.refresh(user)
        return user

    @staticmethod
    async def authenticate_user(
        session: AsyncSession, email: str, password: str
    ) -> Optional[User]:
        """Authenticate user with email and password"""
        user = await UserCRUD.get_user_by_email(session, email)
        if not user or not verify_password(user, password):
            return None
        if not user.is_active:
            return None
        return user

    @staticmethod
    async def delete_user(session: AsyncSession, user: User) -> None:
        """Delete user (soft delete by setting inactive)"""
        user.is_active = False
        old_filename = user.image_file
        await session.delete(user)
        await session.commit()
        if old_filename:
            delete_profile_image(old_filename)


#  @staticmethod
#     async def update_user(
#         session: AsyncSession, user: User, user_data: UserUpdate
#     ) -> User:
"""Update user information"""
# update_data = user_data.model_dump(exclude_unset=True)

# # Handle password separately
# if "password" in update_data and update_data["password"]:
#     set_password(user, update_data.pop("password"))

# # Update other fields
# for field, value in update_data.items():
#     setattr(user, field, value)

# session.add(user)
# await session.commit()
# await session.refresh(user)
# if (
#     user_update.username is not None
#     and user_update.username.lower() != user.username.lower()
# ):
#     result = await db.execute(
#         select(models.User).where(
#             func.lower(models.User.username) == user_update.username.lower(),
#         ),
#     )
#     existing_user = result.scalars().first()
#     if existing_user:
#         raise HTTPException(
#             status_code=status.HTTP_400_BAD_REQUEST,
#             detail="Username already exists",
#         )
