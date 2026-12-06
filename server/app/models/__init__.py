import logging

logger = logging.getLogger(f"models init logger: Filename -> {__name__}")

logger.info(">>> app.models.__init__ START")

from app.models.boards import Board

logger.info(">>> boards ok")
from app.models.cards import Card

logger.info(">>> cards ok")
from app.models.lists import List

logger.info(">>> lists ok")
from app.models.members import members_table

logger.info(">>> members ok")
from app.models.users import User

logger.info(">>> users ok")

__all__ = ["User", "Board", "List", "Card", "members_table"]
logger.info(">>> app.models.__init__ DONE")
