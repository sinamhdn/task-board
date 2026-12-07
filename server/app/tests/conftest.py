import logging
from io import BytesIO

import pytest
import pytest_asyncio
from app.main import app
from app.settings import settings
from app.utils.db import (
    AsyncSessionLocalTest,
    Base,
    async_test_engine,
    create_test_tables_async,
    drop_test_tables_async,
    get_async_db_session,
)
from httpx import ASGITransport, AsyncClient
from PIL import Image
from sqlalchemy.ext.asyncio import AsyncSession

"""
fixtures are pytest feature that automatically executes the function without needing to import it to any test file this is fixture dependency injection

scope is the lifetime of each fixture (once per function, class, module, package, session)

autouse means execute fixture automatically not once a test function or fixture request it

Fixtures can take other fixtures as arguments. Here capture_files(monkeypatch) says "before running capture_files, give me the monkeypatch fixture." monkeypatch is itself a built-in fixture that provides a MonkeyPatch object and — crucially — automatically undoes everything you did with it when the test finishes. That's why the fixture body has no yield and no cleanup: monkeypatch handles it.

Fixtures are also cached per test — if both your test and another fixture request the same fixture, it's called once. That's why patching settings inside one fixture is visible to code called from another, as long as they share the same test.
"""


# disable noise logs while testing
@pytest.fixture(scope="session", autouse=True)
def disable_noisy_logs():
    logging.disable(logging.CRITICAL)

    yield

    logging.disable(logging.NOTSET)


@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_test_database():
    # Create tables once before testing
    await create_test_tables_async()
    try:
        yield
    finally:
        try:
            await drop_test_tables_async()
        finally:
            await async_test_engine.dispose()


@pytest_asyncio.fixture
async def db_session():
    """Every test we run runs the test in a clean database state and tests do conflict with eachother (with rollback we can't undo commited changes)
    Instead of allowing your API endpoints to control the actual database transaction, we create one outside the application.
    Even if your API calls commit(), we configure SQLAlchemy so that the commit doesn't commit the outer transaction.
    A nested transaction is a transaction inside another transaction.
    In SQLAlchemy, nested transactions generally use something called a SAVEPOINT.
    A SAVEPOINT lets a database create a checkpoint inside a transaction.
    join_transaction_mode="create_savepoint" means If the connection already has an external transaction, create a SAVEPOINT for the session instead of taking ownership of the outer transaction.
    when endpoint commits change to database outer transaction still has uncommited changes and can rollback everything
    in summary we create a different transaction for each test
    """
    # Get a database connection
    async with async_test_engine.connect() as connection:
        # Start the outer transaction
        transaction = await connection.begin()
        # Create a session that uses SAVEPOINTs
        session = AsyncSession(
            bind=connection,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )
        try:
            yield session
        finally:
            # Close session
            await session.close()
            # Roll back the outer transaction
            if transaction.is_active:
                await transaction.rollback()


# Create an HTTP client for each test
@pytest_asyncio.fixture
async def client(db_session):
    async def override_get_db():
        yield db_session

    # Preserve any existing overrides
    previous_overrides = app.dependency_overrides.copy()
    app.dependency_overrides[get_async_db_session] = override_get_db
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url=f"http://test",
        ) as test_client:
            yield test_client

    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous_overrides)


@pytest_asyncio.fixture
async def registered_user(client):
    async def _register(user_info):
        response = await client.post(
            "/api/v1/auth/register",
            json=user_info,
        )
        assert response.status_code == 201, response.text
        return response.json()

    return _register


@pytest_asyncio.fixture
async def authenticated_client(client, registered_user):
    # pytest automaticatically runs the functions with matching name to the argument but here we return a function so we need to run it
    await registered_user(
        {
            "first_name": "Test",
            "last_name": "User",
            "email": "test@example.com",
            "password": "Password123",
            "confirm": "Password123",
        }
    )
    # Replace these fields with the actual response fields
    # returned by your login endpoint.
    response = await client.post(
        "/api/v1/auth/login",
        data={
            "username": "test@example.com",
            "password": "Password123",
        },
    )
    assert response.status_code == 200, response.text
    token = response.json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client


@pytest_asyncio.fixture
async def multiple_users_list(client):
    users_data = [
        {
            "first_name": "Alice",
            "last_name": "Smith",
            "email": "alice@example.com",
            "password": "Password123",
            "confirm": "Password123",
        },
        {
            "first_name": "Bob",
            "last_name": "Jones",
            "email": "bob@example.com",
            "password": "Password123",
            "confirm": "Password123",
        },
        {
            "first_name": "Charlie",
            "last_name": "Brown",
            "email": "charlie@example.com",
            "password": "Password123",
            "confirm": "Password123",
        },
    ]

    registered_users = []

    for user_data in users_data:
        response = await client.post(
            "/api/v1/auth/register",
            json=user_data,
        )

        assert response.status_code == 201, response.text
        registered_users.append(response.json())

    return registered_users


# we can use this factory to create users in test function
@pytest_asyncio.fixture
async def user_factory(client):

    async def create_user(
        email,
        first_name="Test",
        last_name="User",
        password="Password123",
    ):
        payload = {
            "first_name": first_name,
            "last_name": last_name,
            "email": email,
            "password": password,
            "confirm": password,
        }

        response = await client.post(
            "/api/v1/auth/register",
            json=payload,
        )

        assert response.status_code == 201, response.text
        return response.json()

    return create_user


# pytest will run code after yield in cleanup phase of test
@pytest_asyncio.fixture
async def authenticated_client_factory(db_session, registered_user):
    clients = []

    async def _make(email, first_name="Test", last_name="User"):
        await registered_user(
            {
                "first_name": first_name,
                "last_name": last_name,
                "email": email,
                "password": "Password123",
                "confirm": "Password123",
            }
        )

        async def override_get_db():
            yield db_session

        app.dependency_overrides[get_async_db_session] = override_get_db
        c = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
        clients.append(c)
        r = await c.post(
            "/api/v1/auth/login",
            data={"username": email, "password": "Password123"},
        )
        assert r.status_code == 200, r.text
        c.headers["Authorization"] = f"Bearer {r.json()['access_token']}"
        return c

    yield _make

    for c in clients:
        await c.aclose()
    app.dependency_overrides.clear()


@pytest.fixture
def capture_files(monkeypatch):
    """
    Record calls to the file helpers instead of touching the real filesystem.
    monkeypatch is a built-in pytest fixture. It temporarily replaces attributes in modules, classes, or dicts, and automatically restores the original when the test finishes (even if the test fails).
    """
    saved, deleted = [], []

    # this simple functions just get bytes and return a file name instead of saving file on the disk
    def fake_save(content: bytes) -> str:
        Image.open(BytesIO(content)).verify()  # raises UnidentifiedImageError
        saved.append(content)
        return f"avatar_{len(saved)}.png"

    # this simle function just gets a file name and add it to deleted list so that the test function can check if deleting worked
    def fake_delete(filename: str) -> None:
        deleted.append(filename)

    # replace functions we call in route with fake ones in memory using monkeypatch
    # what monkeypatch does is that when the router tries to call these functions it calls the fake functions instead
    monkeypatch.setattr(
        "app.routers.users.save_profile_image_bytes", fake_save, raising=True
    )
    monkeypatch.setattr(
        "app.routers.users.delete_profile_image", fake_delete, raising=True
    )

    return {"saved": saved, "deleted": deleted}


@pytest.fixture
def upload_dir(tmp_path, monkeypatch):
    """
    this fixture creates a temporary path and store image there than deletes that path when test finished
    use this if you want to store temp test file in disk instead of memory
    """
    monkeypatch.setattr(settings, "upload_dir", tmp_path)  # whatever the attr is
    yield tmp_path
    for p in tmp_path.iterdir():
        p.unlink()


@pytest.fixture
def make_image_bytes():
    def _make(fmt: str = "PNG", size=(20, 20), color=(200, 30, 30)) -> bytes:
        # we could create a new image and store it as a file on the disk
        # BytesIO creates a reference to file and saves the file to it in memory
        buf = BytesIO()
        Image.new("RGB", size, color).save(buf, format=fmt)
        # reads the whole buffer if you don't set a starting possition
        # buf.seek(0)
        return buf.getvalue()

    return _make


@pytest_asyncio.fixture
async def board_factory(user_factory):
    await user_factory("alice@example.com")
    await user_factory("bob@example.com")
    await user_factory("charlie@example.com")

    async def create_board(
        authenticated_client,
        board_name,
    ):
        payload = {
            "board_name": board_name,
        }

        board_res = await authenticated_client.post(
            "/api/v1/boards",
            json=payload,
        )

        assert board_res.status_code == 201, board_res.text
        board_created = board_res.json()

        user_mail_list = ["alice@example.com", "bob@example.com", "charlie@example.com"]
        for user_mail in user_mail_list:
            member_res = await authenticated_client.post(
                f"/api/v1/boards/{board_created["id"]}/add-member",
                json={"board_member_email": user_mail},
            )
            assert member_res.status_code == 200, member_res.text

        return board_res.json()

    return create_board


@pytest_asyncio.fixture
async def list_factory(board_factory):
    board = await board_factory("board")

    async def create_list(
        authenticated_client,
        list_name,
    ):
        payload = {
            "list_name": list_name,
        }

        response = await authenticated_client.post(
            "/api/v1/lists",
            json=payload,
        )

        assert response.status_code == 201, response.text
        return response.json()

    return create_list


@pytest_asyncio.fixture
async def card_factory(board_factory, list_factory):
    board = await board_factory("board")
    board_list = await list_factory("list")

    async def create_card(
        authenticated_client,
        card_name,
    ):
        payload = {
            "card_name": card_name,
        }

        response = await authenticated_client.post(
            "/api/v1/cards",
            json=payload,
        )

        assert response.status_code == 201, response.text
        return response.json()

    return create_card
