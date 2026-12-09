import json

import pytest
from app.schemas.boards import BoardResponse


@pytest.mark.asyncio
async def test_not_authenticated_boards(client, user_factory):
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

    await user_factory("member@example.com")

    response6 = await client.patch(
        "/api/v1/boards/1/add-member", json={"board_member_email": "member@example.com"}
    )

    response7 = await client.delete(
        "/api/v1/boards/1/delete-member?member_id=3",
    )

    assert response.status_code == 401, response.text
    assert response2.status_code == 401, response2.text
    assert response3.status_code == 401, response3.text
    assert response4.status_code == 401, response4.text
    assert response5.status_code == 401, response5.text
    assert response6.status_code == 401, response6.text
    assert response7.status_code == 401, response7.text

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
    assert response6.json() == {
        "detail": [{"field": "server_error", "msg": "Not authenticated."}]
    }
    assert response7.json() == {
        "detail": [{"field": "server_error", "msg": "Not authenticated."}]
    }

    print("\nResponses")
    print(f"Error response: {response.text}")
    print(f"Error response: {response2.text}")
    print(f"Error response: {response3.text}")
    print(f"Error response: {response4.text}")
    print(f"Error response: {response5.text}")
    print(f"Error response: {response6.text}")
    print(f"Error response: {response7.text}")


@pytest.mark.asyncio
async def test_get_boards(authenticated_client, board_factory):
    await board_factory(authenticated_client, "board1")
    await board_factory(authenticated_client, "board2")
    await board_factory(authenticated_client, "board3")
    await board_factory(authenticated_client, "board4")

    response = await authenticated_client.get("/api/v1/boards")
    assert response.status_code == 200, response.text
    assert len(response.json()) == 4

    print("\nResponses")
    print(f"Success response: {response.text}")


@pytest.mark.asyncio
async def test_get_board_by_id(authenticated_client, board_factory):
    await board_factory(authenticated_client, "board1")
    await board_factory(authenticated_client, "board2")
    await board_factory(authenticated_client, "board3")
    await board_factory(authenticated_client, "board4")

    response = await authenticated_client.get("/api/v1/boards/3")
    assert response.status_code == 200, response.text

    response2 = await authenticated_client.get("/api/v1/boards/100")
    assert response2.status_code == 404, response2.text
    assert response2.json() == {
        "detail": [{"field": "server_error", "msg": "Board not found."}]
    }

    print("\nResponses")
    print(f"Success response: {response.text}")
    print(f"Error response: {response2.text}")


@pytest.mark.asyncio
async def test_create_board(authenticated_client):
    payload = {
        "board_name": "newboard",
    }

    response = await authenticated_client.post(
        "/api/v1/boards",
        json=payload,
    )
    assert response.status_code == 201, response.text

    board = BoardResponse.model_validate(response.json())
    assert board.name == "newboard"

    response2 = await authenticated_client.post(
        "/api/v1/boards",
        json={},
    )
    assert response2.status_code == 422, response2.text
    assert response2.json() == {
        "detail": [
            {
                "field": "board_name",
                "msg": "Field required.",
            }
        ]
    }

    print("\nResponses")
    print(f"Success response: {response.text}")
    print(f"Error response: {response2.text}")


@pytest.mark.asyncio
async def test_update_board(authenticated_client, board_factory):
    await board_factory(authenticated_client, "board1")
    await board_factory(authenticated_client, "board2")
    await board_factory(authenticated_client, "board3")
    await board_factory(authenticated_client, "board4")

    payload = {
        "board_name": "board_updated",
    }

    response = await authenticated_client.patch(
        "/api/v1/boards/2",
        json=payload,
    )
    assert response.status_code == 200, response.text

    board = BoardResponse.model_validate(response.json())
    assert board.name == "board_updated"

    response2 = await authenticated_client.patch(
        "/api/v1/boards/100",
        json=payload,
    )
    assert response2.status_code == 404, response2.text
    assert response2.json() == {
        "detail": [
            {
                "field": "server_error",
                "msg": "Board not found.",
            }
        ]
    }

    print("\nResponses")
    print(f"Success response: {response.text}")
    print(f"Error response: {response2.text}")


@pytest.mark.asyncio
async def test_delete_board(authenticated_client, board_factory):
    await board_factory(authenticated_client, "board1")
    await board_factory(authenticated_client, "board2")
    await board_factory(authenticated_client, "board3")
    await board_factory(authenticated_client, "board4")

    response = await authenticated_client.delete("/api/v1/boards/2")
    assert response.status_code == 204, response.text
    assert response.text == ""  # 204 has no body
    assert "X-Logout-Required" not in response.headers  # board delete ≠ logout

    # Token is still valid; the board is gone
    gone = await authenticated_client.get("/api/v1/boards/2")
    assert gone.status_code == 404, gone.text
    assert gone.json() == {
        "detail": [{"field": "server_error", "msg": "Board not found."}]
    }

    # Deleting again → 404
    response2 = await authenticated_client.delete("/api/v1/boards/2")
    assert response2.status_code == 404, response2.text
    assert response2.json() == {
        "detail": [{"field": "server_error", "msg": "Board not found."}]
    }


@pytest.mark.asyncio
async def test_get_board_members(
    authenticated_client, authenticated_client_factory, board_factory
):
    await board_factory(authenticated_client, "board1")
    await board_factory(authenticated_client, "board2")
    await board_factory(authenticated_client, "board3")
    await board_factory(authenticated_client, "board4")

    user2 = await authenticated_client_factory("test2@example.com")
    await board_factory(user2, "board5")

    response = await authenticated_client.get("/api/v1/boards/2/members")
    assert response.status_code == 200, response.text
    response_processed = json.loads(response.text)
    assert len(response_processed) == 4
    user_mail_list = [
        "test@example.com",
        "alice@example.com",
        "bob@example.com",
        "charlie@example.com",
    ]
    for member in response_processed:
        assert member["email"] in user_mail_list

    response2 = await authenticated_client.get("/api/v1/boards/5/members")
    assert response2.status_code == 403, response2.text
    assert response2.json() == {
        "detail": [
            {"field": "server_error", "msg": "Not authorized to get board members."}
        ]
    }

    print("\nResponses")
    print(f"Success response: {response.text}")
    print(f"Error response: {response2.text}")


@pytest.mark.asyncio
async def test_get_board_member_by_id(
    authenticated_client, authenticated_client_factory, board_factory
):
    await board_factory(authenticated_client, "board1")
    await board_factory(authenticated_client, "board2")
    await board_factory(authenticated_client, "board3")
    await board_factory(authenticated_client, "board4")

    user2 = await authenticated_client_factory("test2@example.com")
    await board_factory(user2, "board5")

    response = await authenticated_client.get("/api/v1/boards/2/members/1")
    assert response.status_code == 200, response.text
    response_processed = json.loads(response.text)
    assert response_processed["email"] == "test@example.com"

    response2 = await authenticated_client.get("/api/v1/boards/5/members/1")
    assert response2.status_code == 403, response2.text
    assert response2.json() == {
        "detail": [
            {"field": "server_error", "msg": "Not authorized to get this board member."}
        ]
    }

    print("\nResponses")
    print(f"Success response: {response.text}")
    print(f"Error response: {response2.text}")


@pytest.mark.asyncio
async def test_add_board_member(
    authenticated_client, authenticated_client_factory, board_factory, user_factory
):
    await board_factory(authenticated_client, "board1")
    await board_factory(authenticated_client, "board2")
    await board_factory(authenticated_client, "board3")
    await board_factory(authenticated_client, "board4")

    user2 = await authenticated_client_factory("test2@example.com")
    await board_factory(user2, "board5")

    await user_factory("member@example.com")

    response = await authenticated_client.patch(
        "/api/v1/boards/1/add-member", json={"board_member_email": "member@example.com"}
    )
    assert response.status_code == 200, response.text
    response_processed = json.loads(response.text)
    assert response_processed["email"] == "member@example.com"

    response2 = await authenticated_client.patch(
        "/api/v1/boards/1/add-member", json={"board_member_email": "test@example.com"}
    )
    assert response2.status_code == 403, response2.text
    assert response2.json() == {
        "detail": [
            {"field": "server_error", "msg": "You can't add current user to members."}
        ]
    }

    await user_factory("member2@example.com")

    response3 = await authenticated_client.patch(
        "/api/v1/boards/100/add-member",
        json={"board_member_email": "member2@example.com"},
    )
    assert response3.status_code == 404, response3.text
    assert response3.json() == {
        "detail": [{"field": "server_error", "msg": "Board not found."}]
    }

    response4 = await authenticated_client.patch(
        "/api/v1/boards/1/add-member",
        json={"board_member_email": "unknownuser@example.com"},
    )
    assert response4.status_code == 404, response4.text
    assert response4.json() == {
        "detail": [{"field": "server_error", "msg": "User not found."}]
    }

    response5 = await authenticated_client.patch(
        "/api/v1/boards/1/add-member",
        json={"board_member_email": "member@example.com"},
    )
    assert response5.status_code == 403, response5.text
    assert response5.json() == {
        "detail": [{"field": "server_error", "msg": "Board member already exists."}]
    }

    response6 = await authenticated_client.patch(
        "/api/v1/boards/1/add-member",
        json={"board_member_email": "member2@example.com"},
    )
    assert response6.status_code == 403, response6.text
    assert response6.json() == {
        "detail": [
            {
                "field": "server_error",
                "msg": "You can't add more than 4 members to a board.",
            }
        ]
    }

    print("\nResponses")
    print(f"Success response: {response.text}")
    print(f"Error response: {response2.text}")
    print(f"Error response: {response3.text}")
    print(f"Error response: {response4.text}")
    print(f"Error response: {response5.text}")


@pytest.mark.asyncio
async def test_delete_board_member(
    authenticated_client, authenticated_client_factory, board_factory, user_factory
):
    await board_factory(authenticated_client, "board1")
    await board_factory(authenticated_client, "board2")
    await board_factory(authenticated_client, "board3")
    await board_factory(authenticated_client, "board4")

    user2 = await authenticated_client_factory("test2@example.com")
    await board_factory(user2, "board5")

    response = await authenticated_client.delete(
        "/api/v1/boards/1/delete-member?member_id=2",
    )
    assert response.status_code == 200, response.text
    response_processed = json.loads(response.text)
    assert response_processed["email"] == "alice@example.com"

    await user_factory("member@example.com")

    response2 = response = await authenticated_client.delete(
        "/api/v1/boards/2/delete-member?member_id=5",
    )
    assert response2.status_code == 404, response2.text
    assert response2.json() == {
        "detail": [{"field": "server_error", "msg": "Board member does not exist."}]
    }

    response3 = response = await authenticated_client.delete(
        "/api/v1/boards/100/delete-member?member_id=2",
    )
    assert response3.status_code == 404, response3.text
    assert response3.json() == {
        "detail": [{"field": "server_error", "msg": "Board not found."}]
    }

    response4 = await authenticated_client.delete(
        "/api/v1/boards/1/delete-member?member_id=100",
    )
    assert response4.status_code == 404, response4.text
    assert response4.json() == {
        "detail": [{"field": "server_error", "msg": "User not found."}]
    }

    response5 = await authenticated_client.delete(
        "/api/v1/boards/1/delete-member?member_id=1",
    )
    assert response5.status_code == 403, response5.text
    assert response5.json() == {
        "detail": [
            {
                "field": "server_error",
                "msg": "You cannot remove yourself from the board.",
            }
        ]
    }

    print("\nResponses")
    print(f"Success response: {response.text}")
    print(f"Error response: {response2.text}")
    print(f"Error response: {response3.text}")
    print(f"Error response: {response4.text}")
    print(f"Error response: {response5.text}")
