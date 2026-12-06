# from dotenv import load_dotenv
import asyncio

# import json
import os
from contextlib import asynccontextmanager

# import socketio
from fastapi import (
    FastAPI,
)
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

# from socketio import events
# from socketio.server import sio
from starlette.exceptions import HTTPException as StarletteHTTPException

from .exceptions.handlers import (
    general_http_exception_handler,
    unhandled_exception_handler,
    validation_exception_handler,
)
from .routers.auth import router as auth_router
from .routers.boards import router as boards_router
from .routers.cards import router as cards_router
from .routers.frontend import router as frontend_router
from .routers.lists import router as lists_router
from .routers.search import router as search_router
from .routers.tests import router as tests_router
from .routers.users import router as users_router
from .routers.ws import router as websocket_router
from .settings import settings
from .utils.auth import periodic_token_cleanup
from .utils.db import create_tables_async, dispose_async_engine

# import app.models


# from pathlib import Path
# load_dotenv(Path(os.path.join(os.path.dirname(os.path.abspath(__file__))), "../.env"))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Startup
    await create_tables_async()
    cleanup_task = asyncio.create_task(periodic_token_cleanup(interval_minutes=30))
    try:
        yield
    finally:
        # Shutdown
        cleanup_task.cancel()
        try:
            await cleanup_task
        except asyncio.CancelledError:
            pass
    await dispose_async_engine()


app = FastAPI(
    title="Trello Clone API",
    description="An API for a simple Trello Clone in React.",
    version="1.0.0",
    lifespan=lifespan,
)


# origins = json.loads(os.getenv("FRONT_END_ORIGINS", "[]"))
origins = settings.front_end_origins
static_dir = os.path.join(os.path.dirname(__file__), "../static")
media_dir = os.path.join(os.path.dirname(__file__), "../media")
os.makedirs(static_dir, exist_ok=True)
os.makedirs(media_dir, exist_ok=True)


app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.mount("/api/v1/static", StaticFiles(directory=static_dir), name="static")
app.mount("/api/v1/media", StaticFiles(directory=media_dir), name="media")
app.include_router(auth_router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(users_router, prefix="/api/v1/users", tags=["users"])
app.include_router(boards_router, prefix="/api/v1/boards", tags=["boards"])
app.include_router(lists_router, prefix="/api/v1/lists", tags=["lists"])
app.include_router(cards_router, prefix="/api/v1/cards", tags=["cards"])
app.include_router(tests_router, prefix="/api/v1/tests", tags=["tests"])
app.include_router(search_router, prefix="/api/v1/search", tags=["search"])
app.include_router(websocket_router, prefix="/api/v1/ws", tags=["ws"])
app.include_router(frontend_router, prefix="", tags=["frontend"])
app.add_exception_handler(StarletteHTTPException, general_http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)

# socket_app = socketio.ASGIApp(sio, other_asgi_app=app)
