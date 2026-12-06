from app.utils.db import Base
from sqlalchemy import Column, ForeignKey, Table

members_table = Table(
    "members",
    Base.metadata,
    Column("user_id", ForeignKey("users.id"), primary_key=True),
    Column("board_id", ForeignKey("boards.id"), primary_key=True),
)
