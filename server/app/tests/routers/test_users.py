import json

import pytest
from app.settings import settings

""" if we put both client and authenticated_client in import both clients are treated as authenticated because we return same client from both fixtures """


@pytest.mark.asyncio
async def test_not_authenticated_users(client, user_factory):
    await user_factory("alice@example.com")
    await user_factory("bob@example.com")
    await user_factory("charlie@example.com")

    response = await client.get("/api/v1/users")
    response2 = await client.get("/api/v1/users/1")
    response3 = await client.patch(
        "/api/v1/users/me",
        json={
            "first_name": "updated_first_name",
            "last_name": "updated_last_name",
            "email": "updated_email@example.com",
            "oldpass": "Password123",
            "password": "Updated_confirm_5",
            "confirm": "Updated_confirm_5",
        },
    )
    response4 = await client.patch(
        "/api/v1/users/1",
        json={
            "first_name": "updated_first_name",
            "last_name": "updated_last_name",
            "email": "updated_email@example.com",
            "oldpass": "Password123",
            "password": "Updated_confirm_5",
            "confirm": "Updated_confirm_5",
        },
    )
    response5 = await client.delete("/api/v1/users/me")
    response6 = await client.delete("/api/v1/users/1")

    assert response.status_code == 401, response.text
    assert response2.status_code == 401, response2.text
    assert response3.status_code == 401, response3.text
    assert response4.status_code == 401, response4.text
    assert response5.status_code == 401, response5.text
    assert response6.status_code == 401, response6.text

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

    print("\nResponses")
    print(f"Error response: {response.text}")
    print(f"Error response: {response2.text}")
    print(f"Error response: {response3.text}")
    print(f"Error response: {response4.text}")
    print(f"Error response: {response5.text}")
    print(f"Error response: {response6.text}")


@pytest.mark.asyncio
async def test_get_users(authenticated_client, user_factory):
    await user_factory("alice@example.com")
    await user_factory("bob@example.com")
    await user_factory("charlie@example.com")

    response = await authenticated_client.get("/api/v1/users")
    assert response.status_code == 200, response.text
    assert len(response.json()) == 4

    print("\nResponses")
    print(f"Success response: {response.text}")


@pytest.mark.asyncio
async def test_get_user_by_id(authenticated_client, user_factory):
    await user_factory("alice@example.com")
    await user_factory("bob@example.com")
    await user_factory("charlie@example.com")

    response = await authenticated_client.get("/api/v1/users/1")
    assert response.status_code == 200, response.text

    response2 = await authenticated_client.get("/api/v1/users/100")
    assert response2.status_code == 404, response2.text
    assert response2.json() == {
        "detail": [{"field": "server_error", "msg": "User not found."}]
    }

    print("\nResponses")
    print(f"Success response: {response.text}")
    print(f"Error response: {response2.text}")


@pytest.mark.asyncio
async def test_patch_logged_in_user(authenticated_client, user_factory):
    await user_factory("alice@example.com")
    await user_factory("bob@example.com")
    await user_factory("charlie@example.com")

    response = await authenticated_client.patch(
        "/api/v1/users/me",
        json={
            "first_name": "updated_first_name",
            "last_name": "updated_last_name",
            "email": "updated_email@example.com",
            "oldpass": "Password123",
            "password": "Updated_password_5",
            "confirm": "Updated_password_5",
        },
    )
    assert response.status_code == 200, response.text

    response2 = await authenticated_client.patch(
        "/api/v1/users/me",
        json={
            "first_name": "updated_first_name",
            "last_name": "updated_last_name",
            "email": "charlie@example.com",
            "oldpass": "Password123",
            "password": "Updated_password_5",
            "confirm": "Updated_password_5",
        },
    )
    assert response2.status_code == 400, response2.text
    assert response2.json() == {
        "detail": [{"field": "email", "msg": "Email already registered."}]
    }

    response3 = await authenticated_client.patch(
        "/api/v1/users/me",
        json={
            "first_name": "updated_first_name",
            "last_name": "updated_last_name",
            "email": "updated_email@example.com",
            "oldpass": "",
            "password": "Updated_confirm_5",
            "confirm": "Updated_confirm_5",
        },
    )
    assert response3.status_code == 422, response3.text
    assert response3.json() == {
        "detail": [
            {
                "field": "oldpass",
                "msg": "Current password is required to set a new password.",
            }
        ]
    }

    response4 = await authenticated_client.patch(
        "/api/v1/users/me",
        json={
            "first_name": "updated_first_name",
            "last_name": "updated_last_name",
            "email": "updated_email@example.com",
            "oldpass": "Password123",
            "password": "Updated_confirm_5",
            "confirm": "Updated_confirm_6",
        },
    )
    assert response4.status_code == 422, response3.text
    assert response4.json() == {
        "detail": [{"field": "confirm", "msg": "Passwords do not match."}]
    }

    response5 = await authenticated_client.patch(
        "/api/v1/users/me",
        json={
            "first_name": "updated_first_name",
            "last_name": "updated_last_name",
            "email": "updated_email@example.com",
            "oldpass": "Password12345",
            "password": "Updated_confirm_5",
            "confirm": "Updated_confirm_5",
        },
    )
    assert response5.status_code == 400, response3.text
    assert response5.json() == {
        "detail": [{"field": "oldpass", "msg": "Old password is not correct."}]
    }

    response6 = await authenticated_client.patch(
        "/api/v1/users/me",
        json={
            "first_name": "updated_first_name",
            "last_name": "updated_last_name",
            "email": "updated_email@example.com",
            "oldpass": "Password12345",
            "password": "Updated_confirm",
            "confirm": "Updated_confirm",
        },
    )
    assert response6.status_code == 422, response6.text
    assert response6.json() == {
        "detail": [
            {
                "field": "password",
                "msg": "Value error, Password must contain at least one digit.",
            }
        ]
    }

    response7 = await authenticated_client.patch(
        "/api/v1/users/me",
        json={
            "first_name": "updated_first_name",
            "last_name": "updated_last_name",
            "email": "updated_email@example.com",
            "oldpass": "Password12345",
            "password": "updated_confirm_5",
            "confirm": "updated_confirm_5",
        },
    )
    assert response7.status_code == 422, response7.text
    assert response7.json() == {
        "detail": [
            {
                "field": "password",
                "msg": "Value error, Password must contain at least one uppercase letter.",
            }
        ]
    }

    response8 = await authenticated_client.patch(
        "/api/v1/users/me",
        json={
            "first_name": "updated_first_name",
            "last_name": "updated_last_name",
            "email": "updated_email@example.com",
            "oldpass": "Password12345",
            "password": "UPDATED_CONFIRM_5",
            "confirm": "UPDATED_CONFIRM_5",
        },
    )
    assert response8.status_code == 422, response8.text
    assert response8.json() == {
        "detail": [
            {
                "field": "password",
                "msg": "Value error, Password must contain at least one lowercase letter.",
            }
        ]
    }

    print("\nResponses")
    print(f"Success response: {response.text}")
    print(f"Error response: {response2.text}")
    print(f"Error response: {response3.text}")
    print(f"Error response: {response4.text}")
    print(f"Error response: {response5.text}")
    print(f"Error response: {response6.text}")
    print(f"Error response: {response7.text}")


@pytest.mark.asyncio
async def test_patch_by_id(authenticated_client, user_factory):
    await user_factory("alice@example.com")
    await user_factory("bob@example.com")
    await user_factory("charlie@example.com")

    response = await authenticated_client.patch(
        "/api/v1/users/1",
        json={
            "first_name": "updated_first_name",
            "last_name": "updated_last_name",
            "email": "updated_email@example.com",
            "oldpass": "Password123",
            "password": "Updated_password_5",
            "confirm": "Updated_password_5",
        },
    )
    assert response.status_code == 200, response.text

    response2 = await authenticated_client.patch(
        "/api/v1/users/1",
        json={
            "first_name": "updated_first_name",
            "last_name": "updated_last_name",
            "email": "charlie@example.com",
            "oldpass": "Password123",
            "password": "Updated_password_5",
            "confirm": "Updated_password_5",
        },
    )
    assert response2.status_code == 400, response2.text
    assert response2.json() == {
        "detail": [{"field": "email", "msg": "Email already registered."}]
    }

    response3 = await authenticated_client.patch(
        "/api/v1/users/1",
        json={
            "first_name": "updated_first_name",
            "last_name": "updated_last_name",
            "email": "updated_email@example.com",
            "oldpass": "",
            "password": "Updated_confirm_5",
            "confirm": "Updated_confirm_5",
        },
    )
    assert response3.status_code == 422, response3.text
    assert response3.json() == {
        "detail": [
            {
                "field": "oldpass",
                "msg": "Current password is required to set a new password.",
            }
        ]
    }

    response4 = await authenticated_client.patch(
        "/api/v1/users/1",
        json={
            "first_name": "updated_first_name",
            "last_name": "updated_last_name",
            "email": "updated_email@example.com",
            "oldpass": "Password123",
            "password": "Updated_confirm_5",
            "confirm": "Updated_confirm_6",
        },
    )
    assert response4.status_code == 422, response3.text
    assert response4.json() == {
        "detail": [{"field": "confirm", "msg": "Passwords do not match."}]
    }

    response5 = await authenticated_client.patch(
        "/api/v1/users/1",
        json={
            "first_name": "updated_first_name",
            "last_name": "updated_last_name",
            "email": "updated_email@example.com",
            "oldpass": "Password12345",
            "password": "Updated_confirm_5",
            "confirm": "Updated_confirm_5",
        },
    )
    assert response5.status_code == 400, response3.text
    assert response5.json() == {
        "detail": [{"field": "oldpass", "msg": "Old password is not correct."}]
    }

    response6 = await authenticated_client.patch(
        "/api/v1/users/1",
        json={
            "first_name": "updated_first_name",
            "last_name": "updated_last_name",
            "email": "updated_email@example.com",
            "oldpass": "Password12345",
            "password": "Updated_confirm",
            "confirm": "Updated_confirm",
        },
    )
    assert response6.status_code == 422, response6.text
    assert response6.json() == {
        "detail": [
            {
                "field": "password",
                "msg": "Value error, Password must contain at least one digit.",
            }
        ]
    }

    response7 = await authenticated_client.patch(
        "/api/v1/users/1",
        json={
            "first_name": "updated_first_name",
            "last_name": "updated_last_name",
            "email": "updated_email@example.com",
            "oldpass": "Password12345",
            "password": "updated_confirm_5",
            "confirm": "updated_confirm_5",
        },
    )
    assert response7.status_code == 422, response7.text
    assert response7.json() == {
        "detail": [
            {
                "field": "password",
                "msg": "Value error, Password must contain at least one uppercase letter.",
            }
        ]
    }

    response8 = await authenticated_client.patch(
        "/api/v1/users/1",
        json={
            "first_name": "updated_first_name",
            "last_name": "updated_last_name",
            "email": "updated_email@example.com",
            "oldpass": "Password12345",
            "password": "UPDATED_CONFIRM_5",
            "confirm": "UPDATED_CONFIRM_5",
        },
    )
    assert response8.status_code == 422, response8.text
    assert response8.json() == {
        "detail": [
            {
                "field": "password",
                "msg": "Value error, Password must contain at least one lowercase letter.",
            }
        ]
    }

    response9 = await authenticated_client.patch(
        "/api/v1/users/3",
        json={
            "first_name": "updated_first_name",
            "last_name": "updated_last_name",
            "email": "updated_email@example.com",
            "oldpass": "Password123",
            "password": "Updated_confirm_5",
            "confirm": "Updated_confirm_5",
        },
    )
    assert response9.status_code == 401, response9.text
    assert response9.json() == {
        "detail": [
            {"field": "server_error", "msg": "Not authorized to update this user."}
        ]
    }

    print("\nResponses")
    print(f"Success response: {response.text}")
    print(f"Error response: {response2.text}")
    print(f"Error response: {response3.text}")
    print(f"Error response: {response4.text}")
    print(f"Error response: {response5.text}")
    print(f"Error response: {response6.text}")
    print(f"Error response: {response7.text}")


@pytest.mark.asyncio
async def test_delete_logged_in_user(authenticated_client, user_factory):
    await user_factory("alice@example.com")
    await user_factory("bob@example.com")
    await user_factory("charlie@example.com")

    response = await authenticated_client.delete("/api/v1/users/me")
    assert response.status_code == 204, response.text
    assert response.text == ""  # 204 has no body
    assert response.headers["X-Logout-Required"] == "true"

    # After deletion the token is blacklisted, so a follow-up call should 401
    me = await authenticated_client.get("/api/v1/users/me")
    assert me.status_code == 401

    print("\nResponses")
    print(f"Success response: {response.text}")


@pytest.mark.asyncio
async def test_delete_user_by_id(authenticated_client, user_factory):
    await user_factory("alice@example.com")
    await user_factory("bob@example.com")
    await user_factory("charlie@example.com")

    response = await authenticated_client.delete("/api/v1/users/1")
    assert response.status_code == 204, response.text
    assert response.text == ""  # 204 has no body
    assert response.headers["X-Logout-Required"] == "true"

    # After deletion the token is blacklisted, so a follow-up call should 401
    me = await authenticated_client.get("/api/v1/users/me")
    assert me.status_code == 401

    print("\nResponses")
    print(f"Success response: {response.text}")


@pytest.mark.asyncio
async def test_upload_profile_picture(
    authenticated_client, user_factory, make_image_bytes, capture_files
):
    await user_factory("alice@example.com")

    response = await authenticated_client.patch(
        "/api/v1/users/1/profile",
        files={"file": ("avatar.png", make_image_bytes(), "image/png")},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["image_file"] == "avatar_1.png"
    assert len(capture_files["saved"]) == 1
    assert capture_files["deleted"] == []  # nothing to replace yet


# pytest auto matically runs fixtures and inject their values to parameters so you dont need to run the function inside the test function
@pytest.mark.asyncio
async def test_upload_replaces_old_file(
    authenticated_client, user_factory, make_image_bytes, capture_files
):
    await user_factory("alice@example.com")

    await authenticated_client.patch(
        "/api/v1/users/1/profile",
        files={"file": ("a.png", make_image_bytes(), "image/png")},
    )
    response = await authenticated_client.patch(
        "/api/v1/users/1/profile",
        files={"file": ("b.jpg", make_image_bytes("JPEG"), "image/jpeg")},
    )

    assert response.status_code == 200, response.text
    assert response.json()["image_file"] == "avatar_2.png"
    assert capture_files["deleted"] == ["avatar_1.png"]  # old one cleaned up


@pytest.mark.asyncio
async def test_upload_for_other_user_forbidden(
    authenticated_client, user_factory, make_image_bytes, capture_files
):
    await user_factory("alice@example.com")
    await user_factory("bob@example.com")

    response = await authenticated_client.patch(
        "/api/v1/users/2/profile",
        files={"file": ("a.png", make_image_bytes(), "image/png")},
    )

    assert response.status_code == 403, response.text
    assert response.json() == {
        "detail": [
            {
                "field": "server_error",
                "msg": "Not authorized to update this user's picture.",
            }
        ]
    }
    assert capture_files["saved"] == []


@pytest.mark.asyncio
async def test_upload_invalid_image(authenticated_client, user_factory, capture_files):
    await user_factory("alice@example.com")

    response = await authenticated_client.patch(
        "/api/v1/users/1/profile",
        files={"file": ("not-an-image.txt", b"hello world", "text/plain")},
    )

    assert response.status_code == 400, response.text
    assert response.json()["detail"][0]["field"] == "server_error"
    assert "Invalid image file" in response.json()["detail"][0]["msg"]


@pytest.mark.asyncio
async def test_upload_too_large(
    authenticated_client, user_factory, make_image_bytes, capture_files, monkeypatch
):
    await user_factory("alice@example.com")
    monkeypatch.setattr(settings, "max_upload_size_bytes", 100)

    response = await authenticated_client.patch(
        "/api/v1/users/1/profile",
        files={"file": ("big.png", make_image_bytes(size=(200, 200)), "image/png")},
    )

    assert response.status_code == 400, response.text
    assert "File too large" in response.json()["detail"][0]["msg"]
    assert capture_files["saved"] == []


@pytest.mark.asyncio
async def test_upload_unauthenticated(client, make_image_bytes, user_factory):
    await user_factory("alice@example.com")

    response = await client.patch(
        "/api/v1/users/1/profile",
        files={"file": ("a.png", make_image_bytes(), "image/png")},
    )

    assert response.status_code == 401, response.text


@pytest.mark.asyncio
async def test_delete_profile_picture(
    authenticated_client, user_factory, make_image_bytes, capture_files
):
    await user_factory("alice@example.com")

    # Seed an uploaded picture first
    await authenticated_client.patch(
        "/api/v1/users/1/profile",
        files={"file": ("a.png", make_image_bytes(), "image/png")},
    )

    response = await authenticated_client.delete("/api/v1/users/1/profile")

    assert response.status_code == 200, response.text
    assert response.json()["image_file"] is None
    assert capture_files["deleted"] == ["avatar_1.png"]


@pytest.mark.asyncio
async def test_delete_profile_picture_none_exists(
    authenticated_client, user_factory, capture_files
):
    await user_factory("alice@example.com")

    response = await authenticated_client.delete("/api/v1/users/1/profile")

    assert response.status_code == 400, response.text
    assert response.json() == {
        "detail": [{"field": "server_error", "msg": "No profile picture to delete."}]
    }
    assert capture_files["deleted"] == []


@pytest.mark.asyncio
async def test_delete_profile_picture_other_user(authenticated_client, user_factory):
    await user_factory("alice@example.com")
    await user_factory("bob@example.com")

    response = await authenticated_client.delete("/api/v1/users/2/profile")

    assert response.status_code == 403, response.text
