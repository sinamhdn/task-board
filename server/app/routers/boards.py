import logging
from dataclasses import field
from typing import Annotated

# from ..models import boards, members
from app.models.boards import Board
from app.models.users import User
from app.schemas.boards import (
    BoardCreateRequest,
    BoardMemberAddRequest,
    BoardResponse,
    BoardResponseWithMembers,
)
from app.schemas.users import UserPublicResponse
from app.utils.auth import AnnotatedCurrentUser
from app.utils.db import (
    AnnotatedAsyncDBSession,
    AsyncSession,
    get_async_db_session,
    get_order_column,
)
from app.utils.ws import manager
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import selectinload

logger = logging.getLogger(f"board router logger: filename -> {__name__}")

router = APIRouter(prefix="", tags=["boards"])


@router.get("", response_model=list[BoardResponse])
async def get_all_owned_boards(
    current_user: AnnotatedCurrentUser,
    db: AnnotatedAsyncDBSession,
    order: str = "updated_at",
    skip: int = 0,
    limit: int = 100,
):
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "field": "server_error",
                "msg": "Not authorized to see these boards please login.",
            },
        )
    boards_query = await db.execute(
        select(Board)
        .options(selectinload(Board.members))
        .order_by(get_order_column(Board, order))
        .offset(skip)
        .limit(limit)
        .where(
            or_(Board.user_id == current_user.id, Board.members.any(id=current_user.id))
        )
    )
    boards = boards_query.scalars().all()
    return list(boards)


@router.get("/{board_id}", response_model=BoardResponse)
async def get_board_by_id(
    board_id: int,
    current_user: AnnotatedCurrentUser,
    db: AnnotatedAsyncDBSession,
):
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "field": "server_error",
                "msg": "Not authorized to see this board please login.",
            },
        )
    board_query = await db.execute(
        select(Board)
        .options(selectinload(Board.owner), selectinload(Board.members))
        .where(Board.id == board_id)
    )
    board = board_query.scalars().first()
    if not board:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"field": "server_error", "msg": "Board not found."},
        )
    return board


@router.post("", response_model=BoardResponse, status_code=status.HTTP_201_CREATED)
async def create_owned_board(
    current_user: AnnotatedCurrentUser,
    db: AnnotatedAsyncDBSession,
    board_data: BoardCreateRequest,
):
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "field": "server_error",
                "msg": "Not authorized to see these boards please login.",
            },
        )
    if not board_data or not hasattr(board_data, "board_name"):
        raise HTTPException(
            status_code=status.HTTP_405_METHOD_NOT_ALLOWED,
            detail={
                "field": "server_error",
                "msg": "Pass the correct board data to create a new board.",
            },
        )
    new_board = Board(name=board_data.board_name, user_id=current_user.id)
    new_board.members.append(current_user)
    db.add(new_board)
    await db.commit()
    await db.refresh(new_board, attribute_names=["owner"])
    return new_board


@router.patch("/{board_id}", response_model=BoardResponse)
async def update_owned_board(
    board_id: int,
    board_update_data: BoardCreateRequest,
    current_user: AnnotatedCurrentUser,
    db: AnnotatedAsyncDBSession,
):
    query_db = await db.execute(
        select(Board).options(selectinload(Board.members)).where(Board.id == board_id)
    )
    board = query_db.scalars().first()
    if not board:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "field": "server_error",
                "msg": "Board not found.",
            },
        )
    if board.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "field": "server_error",
                "msg": "Not authorized to update this board.",
            },
        )
    update_board = board_update_data.model_dump(exclude_unset=True)
    for field, value in update_board.items():
        if field == "board_name":
            field = "name"
        setattr(board, field, value)
    await db.commit()
    await db.refresh(board, attribute_names=["owner"])
    board_data = BoardResponse.model_validate(board).model_dump(mode="json")
    board_channel = f"boards:{board.id}"
    await manager.emit_to_channel(
        channel=board_channel, event="board_updated", board_data=board_data
    )
    return board


@router.delete("/{board_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_board(
    board_id: int,
    current_user: AnnotatedCurrentUser,
    db: AnnotatedAsyncDBSession,
):
    query_db = await db.execute(
        select(Board).options(selectinload(Board.members)).where(Board.id == board_id)
    )
    board = query_db.scalars().first()
    if not board:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "field": "server_error",
                "msg": "Board not found",
            },
        )
    if board.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "field": "server_error",
                "msg": "Not authorized to delete this post",
            },
        )
    # Capture member IDs before deletion
    board_data = BoardResponseWithMembers.model_validate(board).model_dump(mode="json")
    member_ids = [m.id for m in board.members]
    await db.delete(board)
    await db.commit()
    # Notify board channel (all members viewing the board)
    board_channel = f"boards:{board_id}"
    await manager.emit_to_channel(
        channel=board_channel, event="board_removed", board_data=board_data
    )
    manager.drop_channel(channel=board_channel)
    # Notify each member's personal channel + cleanup
    for member_id in member_ids:
        await manager.emit_to_user(
            user_id=member_id, event="board_removed", board_data=board_data
        )


@router.get(
    "/{board_id}/members",
    response_model=list[UserPublicResponse],
    status_code=status.HTTP_200_OK,
)
async def get_all_board_members(
    board_id: int,
    current_user: AnnotatedCurrentUser,
    db: AnnotatedAsyncDBSession,
):
    board_db_query = await db.execute(
        select(Board).options(selectinload(Board.members)).where(Board.id == board_id)
    )
    board = board_db_query.scalars().first()
    if not board:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "field": "server_error",
                "msg": "Board not found",
            },
        )
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "field": "server_error",
                "msg": "Not authorized to get board members please login.",
            },
        )
    is_owner = current_user.id == board.user_id
    is_member = any(member.id == current_user.id for member in board.members)
    if not is_owner and not is_member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "field": "server_error",
                "msg": "Not authorized to get board members.",
            },
        )
    return board.members


@router.get(
    "/{board_id}/members/{member_id}",
    response_model=UserPublicResponse,
    status_code=status.HTTP_200_OK,
)
async def get_board_member_by_id(
    board_id: int,
    member_id: int,
    current_user: AnnotatedCurrentUser,
    db: AnnotatedAsyncDBSession,
):
    board_db_query = await db.execute(
        select(Board).options(selectinload(Board.members)).where(Board.id == board_id)
    )
    board = board_db_query.scalars().first()
    if not board:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "field": "server_error",
                "msg": "Board not found",
            },
        )
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "field": "server_error",
                "msg": "Not authorized to get this board member please login.",
            },
        )
    is_owner = current_user.id == board.user_id
    is_member = any(member.id == current_user.id for member in board.members)
    if not is_owner and not is_member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "field": "server_error",
                "msg": "Not authorized to get this board member.",
            },
        )
    for member in board.members:
        if member.id == member_id:
            return member
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail={
            "field": "server_error",
            "msg": "No member found with this id.",
        },
    )


@router.patch(
    "/{board_id}/add-member",
    response_model=UserPublicResponse,
    status_code=status.HTTP_200_OK,
)
async def add_new_board_member(
    board_id: int,
    board_member_data: BoardMemberAddRequest,
    current_user: AnnotatedCurrentUser,
    db: AnnotatedAsyncDBSession,
):
    board_db_query = await db.execute(
        select(Board).options(selectinload(Board.members)).where(Board.id == board_id)
    )
    board = board_db_query.scalars().first()
    if not board:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "field": "server_error",
                "msg": "Board not found.",
            },
        )
    if board_member_data.board_member_email == current_user.email:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "field": "server_error",
                "msg": "You can't add current user to members.",
            },
        )
    user_db_query = await db.execute(
        select(User).where(User.email == board_member_data.board_member_email)
    )
    user = user_db_query.scalars().first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"field": "server_error", "msg": "User not found."},
        )
    board_members_email_list = [x.email for x in board.members]
    if board_member_data.board_member_email in board_members_email_list:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "field": "server_error",
                "msg": "Board member already exists.",
            },
        )
    if len(board_members_email_list) > 4:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "field": "server_error",
                "msg": "You can't add more than 4 members to a board.",
            },
        )
    board.members.append(user)
    await db.commit()
    await db.refresh(board, attribute_names=["owner"])
    board_data = BoardResponse.model_validate(board).model_dump(mode="json")
    user_data = UserPublicResponse.model_validate(user).model_dump(mode="json")
    # Broadcast to board channel - all existing members see new member
    board_channel = f"boards:{board_id}"
    await manager.emit_to_channel(
        channel=board_channel,
        event="member_added",
        board_data=board_data,
        member_data=user_data,
    )
    # Add new member to board channel if they're online
    manager.subscribe_user_to_channel(user_id=user.id, channel=board_channel)
    # Notify new member via their personal channel
    await manager.emit_to_user(
        user_id=user.id,
        event="member_added",
        board_data=board_data,
        member_data=user_data,
    )
    return user


@router.delete(
    "/{board_id}/delete-member",
    response_model=UserPublicResponse,
    status_code=status.HTTP_200_OK,
)
async def delete_board_member(
    board_id: int,
    member_id: int,
    current_user: AnnotatedCurrentUser,
    db: AnnotatedAsyncDBSession,
):
    board_db_query = await db.execute(
        select(Board).options(selectinload(Board.members)).where(Board.id == board_id)
    )
    board = board_db_query.scalars().first()
    if not board:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "field": "server_error",
                "msg": "Board not found.",
            },
        )
    if member_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "field": "server_error",
                "msg": "You cannot remove yourself from the board.",
            },
        )
    user_db_query = await db.execute(select(User).where(User.id == member_id))
    user = user_db_query.scalars().first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"field": "server_error", "msg": "User not found."},
        )
    board_members_id_list = [x.id for x in board.members]
    if member_id not in board_members_id_list:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "field": "server_error",
                "msg": "Board member does not exist.",
            },
        )
    user_id = user.id
    board.members.remove(user)
    await db.commit()
    await db.refresh(board, attribute_names=["owner"])
    # user_data = UserPublicResponse.model_validate(user).model_dump(mode="json")
    # board_data = BoardResponse.model_validate(board).model_dump(mode="json")
    board_channel = f"boards:{board_id}"
    # Broadcast to board channel - all members see member removed
    await manager.emit_to_channel(
        channel=board_channel,
        event="member_removed",
        board_id=board_id,
        member_id=user_id,
    )
    # Notify removed member via their personal channel
    await manager.emit_to_user(
        user_id=user.id,
        event="member_removed",
        board_id=board_id,
        member_id=user_id,
    )
    # Cleanup: remove connections from board channel and user channel
    manager.unsubscribe_user_from_channel(user_id, f"boards:{board_id}")
    return user
