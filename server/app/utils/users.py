import logging

from app.models.users import User
from app.utils.db import AnnotatedAsyncDBSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

logger = logging.getLogger(f"users utils logger: filename -> {__name__}")


async def get_board_channels_user_is_member(db: AnnotatedAsyncDBSession, user_id: int):
    """
    Return every `board:{id}` channel name this user is a member of.
    """
    result = await db.execute(
        select(User)
        .options(selectinload(User.membered_boards))
        .where(User.id == user_id)
        # .distinct()
    )
    user = result.scalars().first()
    if not user:
        return None
    return [f"boards:{board.id}" for board in user.membered_boards]
