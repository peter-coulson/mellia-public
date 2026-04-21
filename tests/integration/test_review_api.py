"""
Minimal Review API smoke tests.
"""

from datetime import datetime, timedelta, timezone

import psycopg2
from psycopg2.extras import RealDictCursor
import pytest
from fastapi.testclient import TestClient

from src.api.main import app, get_db
from tests.conftest import SCHEMA, create_test_card, get_test_database_url


@pytest.fixture
def db():
    conn = psycopg2.connect(get_test_database_url())
    conn.autocommit = False

    with conn.cursor(cursor_factory=RealDictCursor) as cursor:
        cursor.execute(SCHEMA)
        conn.commit()

        # Clean up any existing test data (use TRUNCATE CASCADE for dictionary tables)
        cursor.execute("TRUNCATE sense_examples, sense_definitions, source_definitions CASCADE")
        cursor.execute("TRUNCATE jobs, reviews, cards CASCADE")
        cursor.execute("TRUNCATE skipped, priority_words CASCADE")
        cursor.execute("TRUNCATE user_language_preferences, rate_limits CASCADE")
        cursor.execute("TRUNCATE decks CASCADE")
        cursor.execute("TRUNCATE dictionary_senses, dictionary_words CASCADE")
        cursor.execute("TRUNCATE users CASCADE")
        conn.commit()

    yield conn

    # Cleanup after test (use TRUNCATE CASCADE for dictionary tables)
    with conn.cursor() as cursor:
        cursor.execute("TRUNCATE sense_examples, sense_definitions, source_definitions CASCADE")
        cursor.execute("TRUNCATE jobs, reviews, cards CASCADE")
        cursor.execute("TRUNCATE skipped, priority_words CASCADE")
        cursor.execute("TRUNCATE user_language_preferences, rate_limits CASCADE")
        cursor.execute("TRUNCATE decks CASCADE")
        cursor.execute("TRUNCATE dictionary_senses, dictionary_words CASCADE")
        cursor.execute("TRUNCATE users CASCADE")
        conn.commit()

    conn.close()


@pytest.fixture
def test_user_id() -> str:
    return "dev-user-123"


@pytest.fixture
def test_user(db, test_user_id: str) -> str:
    with db.cursor() as cursor:
        cursor.execute(
            "INSERT INTO users (id, email) VALUES (%s, %s) ON CONFLICT (id) DO NOTHING",
            (test_user_id, "test@example.com")
        )
    db.commit()
    return test_user_id


@pytest.fixture
def test_deck(db, test_user: str) -> int:
    with db.cursor(cursor_factory=RealDictCursor) as cursor:
        cursor.execute(
            "INSERT INTO decks (user_id, language) VALUES (%s, %s) RETURNING id",
            (test_user, "es")
        )
        deck_id = cursor.fetchone()["id"]
    db.commit()
    return deck_id


@pytest.fixture
def client(db) -> TestClient:
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture
def auth_headers() -> dict:
    return {"Authorization": "Bearer dev"}


class TestReviewAPI:
    """Smoke tests for Review API."""

    def test_submit_review(self, client: TestClient, auth_headers: dict, test_user: str, test_deck: int, db):
        """Can submit a review."""
        card_id = create_test_card(
            db, test_user, test_deck,
            word="casa",
            image_url="https://example.com/img.jpg",
            learning_step=0,
            next_review_at=datetime.now(timezone.utc) - timedelta(hours=1),
        )
        response = client.post(f"/api/cards/{card_id}/review", json={"rating": 3}, headers=auth_headers)
        assert response.status_code == 200

    def test_invalid_rating_rejected(self, client: TestClient, auth_headers: dict, test_user: str, test_deck: int, db):
        """Invalid rating is rejected."""
        card_id = create_test_card(
            db, test_user, test_deck,
            word="perro",  # Different word to avoid unique conflict
            image_url="https://example.com/img.jpg",
            learning_step=0,
            next_review_at=datetime.now(timezone.utc) - timedelta(hours=1),
        )
        response = client.post(f"/api/cards/{card_id}/review", json={"rating": 5}, headers=auth_headers)
        assert response.status_code == 400

    def test_get_next_due_card(self, client: TestClient, auth_headers: dict, test_user: str, test_deck: int, db):
        """Can get next due card."""
        create_test_card(
            db, test_user, test_deck,
            word="gato",  # Different word to avoid unique conflict
            image_url="https://example.com/img.jpg",
            learning_step=0,
            next_review_at=datetime.now(timezone.utc) - timedelta(hours=1),
        )
        response = client.get(f"/api/decks/{test_deck}/review/next", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["card"] is not None
