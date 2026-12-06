# import os

from typing import Annotated

from app.settings import settings
from fastapi import Depends
from sqlalchemy import asc, create_engine, desc, event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    pass


# Sync database
# DATABASE_URL = os.getenv(
#     "DATABASE_URL", "postgresql://postgres:password@localhost:5432/test_db"
# )

# Async database
# ASYNC_DATABASE_URL = os.getenv(
#     "DATABASE_ASYNC_URL",
#     "postgresql+asyncpg://postgres:password@localhost:5432/test_db",
# )
# "check_same_thread": Fals ---> this arg is for sqlite

# connect_args={"check_same_thread": False} is for sqlite

engine = create_engine(
    settings.database_url,
    echo=True,
    connect_args={"check_same_thread": False},
)

test_engine = create_engine(
    settings.database_test_url, echo=True, connect_args={"check_same_thread": False}
)

async_engine = create_async_engine(
    settings.database_url_async, echo=True, connect_args={"check_same_thread": False}
)

async_test_engine = create_async_engine(
    settings.database_test_url_async,
    echo=True,
    connect_args={"check_same_thread": False},
)


# with SQLite's default transaction behavior, a SAVEPOINT can be created before a real database transaction has started. Releasing that savepoint can effectively commit the changes, meaning the later rollback doesn't undo them.


# Disables SQLite's automatic transaction handling.
@event.listens_for(async_test_engine.sync_engine, "connect")
def do_connect(dbapi_connection, connection_record):
    dbapi_connection.isolation_level = None


# Makes SQLAlchemy explicitly execute BEGIN whenever a transaction starts.
@event.listens_for(async_test_engine.sync_engine, "begin")
def do_begin(connection):
    connection.exec_driver_sql("BEGIN")


# it is good but not mandatory to use sessionmaker for sync situations
# we do this so we ca change session settings in one location

SessionLocal = sessionmaker(
    bind=engine,
    expire_on_commit=False,
)

SessionLocalTest = sessionmaker(
    bind=test_engine,
    expire_on_commit=False,
)


AsyncSessionLocal = async_sessionmaker(
    async_engine, class_=AsyncSession, expire_on_commit=False
)


AsyncSessionLocalTest = async_sessionmaker(
    async_test_engine, class_=AsyncSession, expire_on_commit=False
)


def create_tables():
    """Create all tables"""
    Base.metadata.create_all(engine)


def create_test_tables():
    Base.metadata.create_all(test_engine)


async def create_tables_async():
    """Create all tables"""
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def create_test_tables_async():
    async with async_test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def drop_test_tables_async():
    async with async_test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


def get_db_session():
    """Get database session"""
    # replace with sessionmaker
    # with Session(engine) as session:
    with SessionLocal() as session:
        yield session


def get_db_test_session():
    """Get database session"""
    # replace with sessionmaker
    # with Session(engine) as session:
    with SessionLocalTest() as session:
        yield session


async def get_async_db_session():
    """Get async database session"""
    # replace with sessionmaker or we can pass engine to AsyncSession function
    # async with AsyncSession() as session:
    # async with AsyncSession(engine) as session:
    async with AsyncSessionLocal() as session:
        yield session


async def get_test_async_db_session():
    """Get async database session"""
    async with AsyncSessionLocalTest() as session:
        yield session


def dispose_sync_engine():
    engine.dispose()


def dispose_sync_test_engine():
    test_engine.dispose()


async def dispose_async_engine():
    await async_engine.dispose()


async def dispose_async_test_engine():
    await async_test_engine.dispose()


def get_order_column(model, order_by: str = "updated_at"):
    # Handle optional descending prefix (e.g., "-created_at")

    order_by = order_by.strip()

    descending = order_by.startswith("-")
    col_name = order_by[1:] if descending else order_by

    column = getattr(model, col_name, None)

    if column is None:
        raise ValueError(f"Invalid column: {col_name}")

    return desc(column) if descending else asc(column)
    # if order_by.startswith("-"):
    #     col_name = order_by[1:]
    #     descending = True
    # else:
    #     col_name = order_by
    #     descending = False

    # if not hasattr(model, col_name):
    #     raise ValueError(f"Invalid column: {col_name}")

    # column = getattr(model, col_name)
    # return desc(column) if descending else asc(column)


AnnotatedAsyncDBSession = Annotated[AsyncSession, Depends(get_async_db_session)]
