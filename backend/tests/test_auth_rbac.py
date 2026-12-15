import pytest


@pytest.mark.usefixtures("db_session")
class TestAuthAPI:
    """Tests for authentication endpoints."""

    def test_login_success(self, client, db_session):
        from app.models import User, UserRole
        from app.core.security import get_password_hash
        
        user = User(
            email="testlogin@calibo.com",
            password_hash=get_password_hash("password123"),
            role=UserRole.LEARNER,
            full_name="Test Login"
        )
        db_session.add(user)
        db_session.commit()
        
        resp = client.post("/api/auth/login", json={
            "email": "testlogin@calibo.com",
            "password": "password123"
        })
        assert resp.status_code == 200
        data = resp.get_json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"

    def test_login_wrong_password(self, client, db_session):
        from app.models import User, UserRole
        from app.core.security import get_password_hash
        
        user = User(
            email="wrongpass@calibo.com",
            password_hash=get_password_hash("correct"),
            role=UserRole.LEARNER,
            full_name="Test"
        )
        db_session.add(user)
        db_session.commit()
        
        resp = client.post("/api/auth/login", json={
            "email": "wrongpass@calibo.com",
            "password": "wrong"
        })
        assert resp.status_code == 401

    def test_login_nonexistent_user(self, client):
        resp = client.post("/api/auth/login", json={
            "email": "nonexistent@calibo.com",
            "password": "password123"
        })
        assert resp.status_code == 401

    def test_login_inactive_user(self, client, db_session):
        from app.models import User, UserRole
        from app.core.security import get_password_hash
        
        user = User(
            email="inactive@calibo.com",
            password_hash=get_password_hash("password123"),
            role=UserRole.LEARNER,
            full_name="Inactive",
            is_active=False
        )
        db_session.add(user)
        db_session.commit()
        
        resp = client.post("/api/auth/login", json={
            "email": "inactive@calibo.com",
            "password": "password123"
        })
        assert resp.status_code == 403

    def test_refresh_token(self, client):
        # Login to get refresh token
        resp = client.post("/api/auth/login", json={
            "email": "learner@calibo.com",
            "password": "learner123"
        })
        refresh_token = resp.get_json()["refresh_token"]
        
        headers = {"Authorization": f"Bearer {refresh_token}"}
        resp = client.post("/api/auth/refresh", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert "access_token" in data
        assert "refresh_token" in data

    def test_refresh_with_access_token_fails(self, client, learner_token):
        headers = {"Authorization": f"Bearer {learner_token}"}
        # Using access token should fail
        resp = client.post("/api/auth/refresh", headers=headers)
        assert resp.status_code == 422

    def test_register_trainer_public(self, client):
        resp = client.post("/api/auth/register/trainer", json={
            "email": "publictrainer@calibo.com",
            "password": "password123",
            "full_name": "Public Trainer",
            "mobile": "9876543210"
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["role"] == "trainer"
        assert data["email"] == "publictrainer@calibo.com"

    def test_register_learner_public(self, client, db_session):
        from app.models import Batch, BatchStatus
        from datetime import date, timedelta
        
        batch = Batch(
            batch_name="Public Batch", course_name="Course",
            start_date=date.today(), end_date=date.today() + timedelta(days=30)
        )
        db_session.add(batch)
        db_session.commit()
        
        resp = client.post("/api/auth/register/learner", json={
            "email": "publiclearner@calibo.com",
            "password": "password123",
            "full_name": "Public Learner",
            "batch_id": batch.id
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["role"] == "learner"
        assert data["current_batch"]["id"] == batch.id

    def test_register_duplicate_email(self, client, db_session):
        from app.models import User, UserRole
        from app.core.security import get_password_hash
        
        user = User(
            email="duplicate@calibo.com",
            password_hash=get_password_hash("password123"),
            role=UserRole.TRAINER,
            full_name="Original"
        )
        db_session.add(user)
        db_session.commit()
        
        resp = client.post("/api/auth/register/trainer", json={
            "email": "duplicate@calibo.com",
            "password": "password123",
            "full_name": "Duplicate"
        })
        assert resp.status_code == 409


class TestRBAC:
    """Integration tests for role-based access control."""

    def test_admin_access_admin_routes(self, client, auth_headers):
        endpoints = [
            ("GET", "/api/admin/batches"),
            ("POST", "/api/admin/batches"),
            ("GET", "/api/admin/trainers"),
            ("POST", "/api/admin/trainers"),
            ("GET", "/api/admin/learners"),
            ("POST", "/api/admin/learners"),
        ]
        for method, endpoint in endpoints:
            if method == "GET":
                resp = getattr(client, method.lower())(endpoint, headers=auth_headers)
            else:
                resp = getattr(client, method.lower())(endpoint, headers=auth_headers, json={})
            assert resp.status_code != 403, f"{method} {endpoint} should not return 403 for admin"

    def test_trainer_denied_admin_routes(self, client, trainer_headers):
        endpoints = [
            "/api/admin/batches",
            "/api/admin/trainers",
            "/api/admin/learners",
        ]
        for endpoint in endpoints:
            resp = client.get(endpoint, headers=trainer_headers)
            assert resp.status_code == 403, f"Trainer should be denied {endpoint}"
            
            resp = client.post(endpoint, headers=trainer_headers, json={})
            assert resp.status_code == 403, f"Trainer should be denied POST {endpoint}"

    def test_learner_denied_admin_routes(self, client, learner_headers):
        endpoints = [
            "/api/admin/batches",
            "/api/admin/trainers",
            "/api/admin/learners",
        ]
        for endpoint in endpoints:
            resp = client.get(endpoint, headers=learner_headers)
            assert resp.status_code == 403, f"Learner should be denied {endpoint}"
            
            resp = client.post(endpoint, headers=learner_headers, json={})
            assert resp.status_code == 403, f"Learner should be denied POST {endpoint}"

    def test_admin_can_access_auth_routes(self, client):
        # Admin can also use auth endpoints - need refresh token
        resp = client.post("/api/auth/login", json={
            "email": "admin@calibo.com",
            "password": "admin123"
        })
        refresh_token = resp.get_json()["refresh_token"]
        headers = {"Authorization": f"Bearer {refresh_token}"}
        resp = client.post("/api/auth/refresh", headers=headers)
        assert resp.status_code == 200

    def test_without_token_returns_401(self, client):
        endpoints = [
            ("GET", "/api/admin/batches"),
            ("GET", "/api/admin/trainers"),
            ("GET", "/api/admin/learners"),
            ("POST", "/api/auth/refresh"),
        ]
        for method, endpoint in endpoints:
            resp = getattr(client, method.lower())(endpoint)
            assert resp.status_code == 401

    def test_trainer_can_access_own_profile(self, client):
        # Verify trainer can use refresh endpoint
        resp = client.post("/api/auth/login", json={
            "email": "trainer@calibo.com",
            "password": "trainer123"
        })
        refresh_token = resp.get_json()["refresh_token"]
        headers = {"Authorization": f"Bearer {refresh_token}"}
        resp = client.post("/api/auth/refresh", headers=headers)
        assert resp.status_code == 200

    def test_learner_can_access_own_profile(self, client):
        resp = client.post("/api/auth/login", json={
            "email": "learner@calibo.com",
            "password": "learner123"
        })
        refresh_token = resp.get_json()["refresh_token"]
        headers = {"Authorization": f"Bearer {refresh_token}"}
        resp = client.post("/api/auth/refresh", headers=headers)
        assert resp.status_code == 200


@pytest.mark.usefixtures("db_session")
class TestValidationErrors:
    """Tests for validation error responses."""

    def test_malformed_json(self, client, auth_headers):
        resp = client.post("/api/admin/batches", headers=auth_headers, 
                          data="not json", content_type="application/json")
        assert resp.status_code == 400

    def test_invalid_date_format(self, client, auth_headers):
        resp = client.post("/api/admin/batches", headers=auth_headers, json={
            "batch_name": "Test", "course_name": "Test",
            "start_date": "invalid-date",
            "end_date": "2026-12-31"
        })
        assert resp.status_code == 400

    def test_invalid_email_format(self, client, auth_headers):
        resp = client.post("/api/admin/trainers", headers=auth_headers, json={
            "email": "not-an-email",
            "password": "password123",
            "full_name": "Test"
        })
        assert resp.status_code == 400

    def test_missing_required_fields(self, client, auth_headers):
        resp = client.post("/api/admin/learners", headers=auth_headers, json={
            "email": "test@calibo.com"
        })
        assert resp.status_code == 400
        data = resp.get_json()
        assert data["error"] == "Validation Error"
        assert len(data["details"]) > 0


from app.models import User, UserRole, Batch, BatchStatus
from app.core.security import get_password_hash