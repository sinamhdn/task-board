import pytest
from app.models.users import User
from app.schemas.users import UserPrivateResponse
from sqlalchemy import select

# test protected clients like this
# @pytest.mark.asyncio
# async def test_some_protected_endpoint(authenticated_client):
#     response = await authenticated_client.get("/api/v1/users/me")
#     assert response.status_code == 200, response.text


@pytest.mark.asyncio
async def test_register_user(client):
    payload = {
        "first_name": "testfirst",
        "last_name": "testlast",
        "email": "test@testmail.com",
        "password": "Testpass1",
        "confirm": "Testpass1",
    }

    response = await client.post(
        "/api/v1/auth/register",
        json=payload,
    )
    assert response.status_code == 201, response.text

    user = UserPrivateResponse.model_validate(response.json())
    assert user.first_name == "testfirst"
    assert user.last_name == "testlast"
    assert user.email == "test@testmail.com"

    response2 = await client.post(
        "/api/v1/auth/register",
        json=payload,
    )
    assert response2.status_code == 400, response2.text
    assert response2.json() == {
        "detail": [{"field": "email", "msg": "Email already registered."}]
    }

    print("\nResponses")
    print(f"Success response: {response.text}")
    print(f"Error response: {response2.text}")


@pytest.mark.asyncio
async def test_user_does_not_exist(client, db_session):
    result = await db_session.execute(
        select(User).where(User.email == "test@testmail.com")
    )
    user = result.scalar_one_or_none()
    assert user is None


# fixture will import registered_user
@pytest.mark.asyncio
async def test_login_user(client, registered_user):
    await registered_user(
        {
            "first_name": "Test",
            "last_name": "User",
            "email": "test@example.com",
            "password": "Password123",
            "confirm": "Password123",
        }
    )

    response = await client.post(
        "/api/v1/auth/login",
        data={
            "username": "test@example.com",
            "password": "Password123",
        },
    )
    assert response.status_code == 200, response.text

    response2 = await client.post(
        "/api/v1/auth/login",
        data={
            "username": "test1@example.com",
            "password": "Password123",
        },
    )
    assert response2.status_code == 401, response2.text
    assert response2.json() == {
        "detail": [{"field": "server_error", "msg": "Incorrect email or password."}]
    }

    response3 = await client.post(
        "/api/v1/auth/login",
        data={
            "username": "test@example.com",
            "password": "Password1234",
        },
    )
    assert response3.status_code == 401, response3.text
    assert response3.json() == {
        "detail": [{"field": "server_error", "msg": "Incorrect email or password."}]
    }

    print("\nResponses")
    print(f"Success response: {response.text}")
    print(f"Error response: {response2.text}")
    print(f"Error response: {response3.text}")
