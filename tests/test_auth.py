from fastapi.testclient import TestClient
from app.auth.security import decode_access_token
from fastapi import FastAPI
from app.api import auth
from app.auth.security import decode_access_token

app = FastAPI()
app.include_router(auth.router)
client = TestClient(app)


user = {"username": "artem","password": "TestPassword123"}

def create_test_user():
    response = client.post("/register", json=user)
    assert response.status_code in (201, 409)


def test_login():
    create_test_user()
    response= client.post("/token",data={"username": "artem" ,"password": "TestPassword123"})
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert "access_token" in response.json()
    payload = decode_access_token(response.json()["access_token"])
    assert payload.is_admin is False

def test_wrong_password():
    create_test_user()
    response= client.post("/token",data={"username": "artem", "password": "wrongone"})
    assert response.status_code == 401

def test_uknown_user():
    response= client.post("/token",data={"username": "uknown_user", "password": "TestPassword123"})
    assert response.status_code == 401

def test_missing_password():
    create_test_user()
    response = client.post("/token",data={"username": "artem"})
    assert response.status_code == 422