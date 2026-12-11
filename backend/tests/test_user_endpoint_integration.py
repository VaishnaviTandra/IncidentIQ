"""Integration test that inserts a user through the real PostgreSQL database."""

import unittest
from datetime import datetime
from uuid import uuid4

from fastapi.testclient import TestClient

from app.database import get_db
from app.main import app
from app.models.user import User


class UserEndpointIntegrationTest(unittest.TestCase):
    def test_create_user_persists_to_database(self) -> None:
        unique_id = uuid4().hex
        email = f"api-test-{unique_id}@example.com"

        with TestClient(app) as client:
            response = client.post(
                "/users",
                json={
                    "name": f"API Test User {unique_id[:8]}",
                    "email": email,
                    "password": "integration-test-password",
                },
            )

        self.assertEqual(response.status_code, 201, response.text)
        response_data = response.json()
        self.assertNotIn("password_hash", response_data)

        db = next(get_db())
        try:
            stored_user = db.query(User).filter(User.id == response_data["id"]).one()
            self.assertEqual(stored_user.email, email)
            self.assertIsInstance(stored_user.created_at, datetime)
            self.assertIsNotNone(stored_user.created_at.tzinfo)
        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()
