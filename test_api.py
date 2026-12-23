"""Воспроизводимые интеграционные тесты HTTP без внешнего сервера."""
import unittest
from datetime import timedelta
import jwt
from fastapi.testclient import TestClient
import main

client = TestClient(main.app)
def token(user, password):
    response = client.post("/api/v1/token", data={"username": user, "password": password})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]

def headers(value):
    return {"Authorization": f"Bearer {value}"}

class SecurityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client_token = token("client", "ClientDemo2026!")
        cls.admin_token = token("admin", "AdminDemo2026!")

    def test_01_health(self):
        r = client.get("/api/v1/health")
        self.assertEqual((r.status_code, r.json()), (200, {"status": "ok"}))

    def test_02_login(self):
        r = client.post("/api/v1/token", data={"username": "client", "password": "ClientDemo2026!"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["token_type"], "bearer")
        self.assertEqual(len(r.json()["access_token"].split(".")), 3)

    def test_03_wrong_password(self):
        r = client.post("/api/v1/token", data={"username": "client", "password": "wrong"})
        self.assertEqual(r.status_code, 401)

    def test_04_no_token(self):
        self.assertEqual(client.get("/api/v1/me").status_code, 401)

    def test_05_valid_token(self):
        r = client.get("/api/v1/me", headers=headers(self.client_token))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {"username": "client", "role": "client"})

    def test_06_portfolio(self):
        r = client.get("/api/v1/portfolio", headers=headers(self.client_token))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), [{"symbol":"SBER","quantity":10},{"symbol":"GAZP","quantity":5}])

    def test_07_expired(self):
        expired = main.create_token("client", timedelta(seconds=-1))
        r = client.get("/api/v1/me", headers=headers(expired))
        self.assertEqual(r.status_code, 401)
        self.assertEqual(r.json()["detail"], "Token expired")

    def test_08_wrong_signature(self):
        payload = jwt.decode(self.client_token, options={"verify_signature": False})
        forged = jwt.encode(payload, "different-key-for-testing-1234567", algorithm="HS256")
        self.assertEqual(client.get("/api/v1/me", headers=headers(forged)).status_code, 401)

    def test_09_client_forbidden(self):
        r = client.get("/api/v1/admin/users", headers=headers(self.client_token))
        self.assertEqual(r.status_code, 403)

    def test_10_admin_allowed(self):
        r = client.get("/api/v1/admin/users", headers=headers(self.admin_token))
        self.assertEqual(r.status_code, 200)
        self.assertEqual({u["role"] for u in r.json()}, {"client", "admin"})
        self.assertTrue(all(set(u) == {"username", "role"} for u in r.json()))

    def test_11_unknown_subject(self):
        self.assertEqual(client.get("/api/v1/me", headers=headers(main.create_token("missing"))).status_code, 401)

    def test_12_docs(self):
        self.assertEqual(client.get("/docs").status_code, 200)
        self.assertIn("/api/v1/admin/users", client.get("/openapi.json").json()["paths"])

if __name__ == "__main__":
    unittest.main(verbosity=2)
