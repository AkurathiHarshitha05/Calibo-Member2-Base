import pytest
from datetime import date, timedelta


@pytest.mark.usefixtures("db_session")
class TestTrainerAPI:
    """Tests for Trainer CRUD and assignment endpoints."""

    def test_create_trainer_success(self, client, auth_headers):
        resp = client.post("/api/admin/trainers", headers=auth_headers, json={
            "email": "newtrainer@calibo.com",
            "password": "trainerpass123",
            "full_name": "New Trainer",
            "mobile": "9876543210"
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["email"] == "newtrainer@calibo.com"
        assert data["full_name"] == "New Trainer"
        assert data["role"] == "trainer"
        assert data["is_active"] is True
        assert data["assigned_batches"] == []
        assert "id" in data

    def test_create_trainer_duplicate_email(self, client, auth_headers, sample_trainer):
        resp = client.post("/api/admin/trainers", headers=auth_headers, json={
            "email": sample_trainer.email,
            "password": "password123",
            "full_name": "Another Trainer"
        })
        assert resp.status_code == 409
        data = resp.get_json()
        assert data["error"] == "Conflict"

    def test_create_trainer_validation(self, client, auth_headers):
        # Missing required fields
        resp = client.post("/api/admin/trainers", headers=auth_headers, json={
            "email": "invalid"
        })
        assert resp.status_code == 400
        
        # Short password
        resp = client.post("/api/admin/trainers", headers=auth_headers, json={
            "email": "test@calibo.com",
            "password": "short",
            "full_name": "Test"
        })
        assert resp.status_code == 400

    def test_list_trainers(self, client, auth_headers, sample_trainer):
        resp = client.get("/api/admin/trainers", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["total"] >= 1
        trainer = next(t for t in data["items"] if t["id"] == sample_trainer.id)
        assert trainer["email"] == sample_trainer.email
        assert "assigned_batches" in trainer

    def test_list_trainers_pagination(self, client, auth_headers, db_session):
        for i in range(15):
            t = User(
                email=f"trainer{i}@calibo.com", password_hash=get_password_hash("pass"),
                role=UserRole.TRAINER, full_name=f"Trainer {i}"
            )
            db_session.add(t)
        db_session.commit()
        
        resp = client.get("/api/admin/trainers?page=1&size=10", headers=auth_headers)
        data = resp.get_json()
        assert len(data["items"]) == 10
        assert data["total"] >= 15

    def test_update_trainer(self, client, auth_headers, sample_trainer):
        resp = client.patch(f"/api/admin/trainers/{sample_trainer.id}", headers=auth_headers, json={
            "full_name": "Updated Name",
            "mobile": "9999999999"
        })
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["full_name"] == "Updated Name"
        assert data["mobile"] == "9999999999"

    def test_update_trainer_not_found(self, client, auth_headers):
        resp = client.patch("/api/admin/trainers/99999", headers=auth_headers, json={
            "full_name": "Nope"
        })
        assert resp.status_code == 404

    def test_toggle_trainer_status(self, client, auth_headers, sample_trainer):
        assert sample_trainer.is_active is True
        
        resp = client.patch(f"/api/admin/trainers/{sample_trainer.id}/status", 
                           headers=auth_headers, json={"is_active": False})
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["is_active"] is False
        
        # Toggle back
        resp = client.patch(f"/api/admin/trainers/{sample_trainer.id}/status", 
                           headers=auth_headers, json={"is_active": True})
        assert resp.status_code == 200
        assert resp.get_json()["is_active"] is True

    def test_assign_batches_to_trainer(self, client, auth_headers, sample_trainer, sample_batch, db_session):
        resp = client.post(f"/api/admin/trainers/{sample_trainer.id}/batches", 
                          headers=auth_headers, json={"batch_ids": [sample_batch.id]})
        assert resp.status_code == 200
        data = resp.get_json()
        assert len(data) == 1
        assert data[0]["id"] == sample_batch.id

    def test_assign_batches_bulk(self, client, auth_headers, sample_trainer, db_session):
        batches = []
        for i in range(3):
            b = Batch(
                batch_name=f"Batch {i}", course_name="Course",
                start_date=date.today(), end_date=date.today() + timedelta(days=30)
            )
            db_session.add(b)
            batches.append(b)
        db_session.commit()
        
        batch_ids = [b.id for b in batches]
        resp = client.post(f"/api/admin/trainers/{sample_trainer.id}/batches", 
                          headers=auth_headers, json={"batch_ids": batch_ids})
        assert resp.status_code == 200
        data = resp.get_json()
        assert len(data) == 3

    def test_assign_batches_prevents_duplicates(self, client, auth_headers, sample_trainer, sample_batch, db_session):
        # Assign once
        db_session.add(TrainerBatch(trainer_id=sample_trainer.id, batch_id=sample_batch.id))
        db_session.commit()
        
        # Assign again - should not duplicate
        resp = client.post(f"/api/admin/trainers/{sample_trainer.id}/batches", 
                          headers=auth_headers, json={"batch_ids": [sample_batch.id]})
        assert resp.status_code == 200
        data = resp.get_json()
        assert len(data) == 1

    def test_assign_batches_invalid_batch(self, client, auth_headers, sample_trainer):
        resp = client.post(f"/api/admin/trainers/{sample_trainer.id}/batches", 
                          headers=auth_headers, json={"batch_ids": [99999]})
        assert resp.status_code == 404

    def test_assign_batches_inactive_batch_rejected(self, client, auth_headers, sample_trainer, db_session):
        inactive = Batch(
            batch_name="Inactive", course_name="Course",
            start_date=date.today() - timedelta(days=60),
            end_date=date.today() - timedelta(days=1),
            status=BatchStatus.INACTIVE
        )
        db_session.add(inactive)
        db_session.commit()
        
        resp = client.post(f"/api/admin/trainers/{sample_trainer.id}/batches", 
                          headers=auth_headers, json={"batch_ids": [inactive.id]})
        assert resp.status_code == 404

    def test_trainer_requires_admin(self, client, trainer_headers, learner_headers):
        resp = client.get("/api/admin/trainers", headers=trainer_headers)
        assert resp.status_code == 403
        resp = client.post("/api/admin/trainers", headers=trainer_headers, json={})
        assert resp.status_code == 403


from app.models import User, UserRole, Batch, BatchStatus, TrainerBatch
from app.core.security import get_password_hash