import pytest


@pytest.mark.asyncio
async def test_not_authenticated(client, user_factory):
    await user_factory("alice@example.com")
    await user_factory("bob@example.com")
    await user_factory("charlie@example.com")

    response = await client.get("/api/v1/boards")
    response2 = await client.get("/api/v1/boards/1")
    response3 = await client.post(
        "/api/v1/boards",
        json={
            "board_name": "board",
        },
    )
    response4 = await client.patch(
        "/api/v1/boards/1",
        json={
            "board_name": "board_updated",
        },
    )
    response5 = await client.delete("/api/v1/boards/1")

    assert response.status_code == 401, response.text
    assert response2.status_code == 401, response2.text
    assert response3.status_code == 401, response3.text
    assert response4.status_code == 401, response4.text
    assert response5.status_code == 401, response5.text

    assert response.json() == {
        "detail": [{"field": "server_error", "msg": "Not authenticated."}]
    }
    assert response2.json() == {
        "detail": [{"field": "server_error", "msg": "Not authenticated."}]
    }
    assert response3.json() == {
        "detail": [{"field": "server_error", "msg": "Not authenticated."}]
    }
    assert response4.json() == {
        "detail": [{"field": "server_error", "msg": "Not authenticated."}]
    }
    assert response5.json() == {
        "detail": [{"field": "server_error", "msg": "Not authenticated."}]
    }

    print("\nResponses")
    print(f"Error response: {response.text}")
    print(f"Error response: {response2.text}")
    print(f"Error response: {response3.text}")
    print(f"Error response: {response4.text}")
    print(f"Error response: {response5.text}")
