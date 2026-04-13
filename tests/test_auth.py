import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app


@pytest.mark.asyncio
async def test_register_user():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/users/", json={
            "email": "test@example.com",
            "password": "123456",
            "role": "user"
        })
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "test@example.com"


@pytest.mark.asyncio
async def test_login_and_access_protected():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # Регистрация
        await ac.post("/users/", json={"email": "test2@example.com", "password": "123"})
        # Логин
        resp = await ac.post("/token", data={"username": "test2@example.com", "password": "123"})
        assert resp.status_code == 200
        token = resp.json()["access_token"]
        # Доступ к защищённому ресурсу
        headers = {"Authorization": f"Bearer {token}"}
        resp2 = await ac.get("/users/me", headers=headers)
        assert resp2.status_code == 200
        # Доступ без токена
        resp3 = await ac.get("/users/me")
        assert resp3.status_code == 401


@pytest.mark.asyncio
async def test_wrong_password():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        await ac.post("/users/", json={"email": "test3@example.com", "password": "correct"})
        resp = await ac.post("/token", data={"username": "test3@example.com", "password": "wrong"})
        assert resp.status_code == 401
