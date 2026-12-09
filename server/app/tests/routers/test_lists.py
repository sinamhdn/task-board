import json

import pytest
from app.schemas.boards import BoardResponse
from app.schemas.list import ListCreateRequest


@pytest.mark.asyncio
async def test_not_authenticated_lists(client):
    response = await client.get(f"/api/v1/lists?board_id=1")
    response2 = await client.get(f"/api/v1/lists/1?board_id=1")
    response3 = await client.post(
        f"/api/v1/lists",
        json={"list_name": "list no authenticated", "board_id": "1"},
    )
    response4 = await client.patch(
        f"/api/v1/lists/1",
        json={"list_name": "list updated", "board_id": "1"},
    )
    response5 = await client.delete(f"/api/v1/lists/1?board_id=1")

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


@pytest.mark.asyncio
async def test_get_lists(authenticated_client, board_factory, list_factory):
    board = await board_factory(authenticated_client, "board")
    await list_factory(authenticated_client, "list1", board["id"])
    await list_factory(authenticated_client, "list2", board["id"])
    await list_factory(authenticated_client, "list3", board["id"])
    await list_factory(authenticated_client, "list4", board["id"])

    response = await authenticated_client.get(f"/api/v1/lists?board_id={board['id']}")
    assert response.status_code == 200, response.text
    assert len(response.json()) == 4

    response2 = await authenticated_client.get(f"/api/v1/lists?board_id=10")
    assert response2.status_code == 404, response2.text
    assert response2.json() == {
        "detail": [{"field": "server_error", "msg": "Board not found."}]
    }

    board2 = await board_factory(authenticated_client, "board2")
    response3 = await authenticated_client.get(f"/api/v1/lists?board_id={board2['id']}")
    assert response3.status_code == 404, response3.text
    assert response3.json() == {
        "detail": [{"field": "server_error", "msg": "No list item found."}]
    }

    print("\nResponses")
    print(f"Success response: {response.text}")
    print(f"Error response: {response2.text}")
    print(f"Error response: {response3.text}")


@pytest.mark.asyncio
async def test_get_list_by_id(authenticated_client, board_factory, list_factory):
    board = await board_factory(authenticated_client, "board")
    await list_factory(authenticated_client, "list1", board["id"])
    await list_factory(authenticated_client, "list2", board["id"])
    await list_factory(authenticated_client, "list3", board["id"])
    await list_factory(authenticated_client, "list4", board["id"])

    response = await authenticated_client.get(f"/api/v1/lists/1?board_id=1")
    assert response.status_code == 200, response.text

    response2 = await authenticated_client.get(f"/api/v1/lists/1?board_id=10")
    assert response2.status_code == 404, response2.text
    assert response2.json() == {
        "detail": [{"field": "server_error", "msg": "Board not found."}]
    }

    board2 = await board_factory(authenticated_client, "board2")
    response3 = await authenticated_client.get(
        f"/api/v1/lists/1?board_id={board2['id']}"
    )
    assert response3.status_code == 404, response3.text
    assert response3.json() == {
        "detail": [{"field": "server_error", "msg": "List not found."}]
    }

    print("\nResponses")
    print(f"Success response: {response.text}")
    print(f"Error response: {response2.text}")
    print(f"Error response: {response3.text}")


@pytest.mark.asyncio
async def test_create_list(authenticated_client, board_factory):
    board = await board_factory(authenticated_client, "board")
    payload = {"list_name": "newlist", "board_id": f"{board['id']}"}

    response = await authenticated_client.post(
        "/api/v1/lists",
        json=payload,
    )
    assert response.status_code == 201, response.text

    blist = ListCreateRequest.model_validate(response.json())
    assert blist.list_name == "newlist"
    assert blist.board_id == board["id"]

    response2 = await authenticated_client.post(
        "/api/v1/lists",
        json={"list_name": "newlist", "board_id": "10"},
    )
    assert response2.status_code == 422, response2.text
    assert response2.json() == {
        "detail": [
            {
                "field": "board_name",
                "msg": "Board not found.",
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
