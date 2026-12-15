import pytest
from datetime import date, timedelta


@pytest.mark.usefixtures("db_session")
class TestLearnerAPI:
    """Tests for Learner CRUD, batch assignment, and transfer endpoints."""

    def test_create_learner_success(self, client, auth_headers):
        resp = client.post("/api/admin/learners", headers=auth_headers, json={
            "email": "newlearner@calibo.com",
            "password": "learnerpass123",
            "full_name": "New Learner",
            "mobile": "9876543210"
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["email"] == "newlearner@calibo.com"
        assert data["full_name"] == "New Learner"
        assert data["role"] == "learner"
        assert data["is_active"] is True
        assert data["current_batch"] is None
        assert data["batch_history"] == []
        assert "id" in data

    def test_create_learner_with_batch(self, client, auth_headers, sample_batch):
        resp = client.post("/api/admin/learners", headers=auth_headers, json={
            "email": "learnerwithbatch@calibo.com",
            "password": "password123",
            "full_name": "Learner With Batch",
            "batch_id": sample_batch.id
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["current_batch"]["id"] == sample_batch.id

    def test_create_learner_duplicate_email(self, client, auth_headers, sample_learner):
        resp = client.post("/api/admin/learners", headers=auth_headers, json={
            "email": sample_learner.email,
            "password": "password123",
            "full_name": "Another Learner"
        })
        assert resp.status_code == 409

    def test_create_learner_invalid_batch(self, client, auth_headers):
        resp = client.post("/api/admin/learners", headers=auth_headers, json={
            "email": "test@calibo.com",
            "password": "password123",
            "full_name": "Test",
            "batch_id": 99999
        })
        assert resp.status_code == 404

    def test_list_learners(self, client, auth_headers, sample_learner):
        resp = client.get("/api/admin/learners", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["total"] >= 1
        learner = next(l for l in data["items"] if l["id"] == sample_learner.id)
        assert learner["email"] == sample_learner.email
        assert "current_batch" in learner
        assert "batch_history" in learner

    def test_list_learners_pagination(self, client, auth_headers, db_session):
        for i in range(25):
            l = User(
                email=f"learner{i}@calibo.com", password_hash=get_password_hash("pass"),
                role=UserRole.LEARNER, full_name=f"Learner {i}"
            )
            db_session.add(l)
        db_session.commit()
        
        resp = client.get("/api/admin/learners?page=2&size=10", headers=auth_headers)
        data = resp.get_json()
        assert data["page"] == 2
        assert data["size"] == 10

    def test_update_learner(self, client, auth_headers, sample_learner):
        resp = client.patch(f"/api/admin/learners/{sample_learner.id}", headers=auth_headers, json={
            "full_name": "Updated Learner",
            "mobile": "8888888888"
        })
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["full_name"] == "Updated Learner"
        assert data["mobile"] == "8888888888"

    def test_update_learner_not_found(self, client, auth_headers):
        resp = client.patch("/api/admin/learners/99999", headers=auth_headers, json={
            "full_name": "Nope"
        })
        assert resp.status_code == 404

    def test_toggle_learner_status(self, client, auth_headers, sample_learner):
        assert sample_learner.is_active is True
        
        resp = client.patch(f"/api/admin/learners/{sample_learner.id}/status", 
                           headers=auth_headers, json={"is_active": False})
        assert resp.status_code == 200
        assert resp.get_json()["is_active"] is False
        
        resp = client.patch(f"/api/admin/learners/{sample_learner.id}/status", 
                           headers=auth_headers, json={"is_active": True})
        assert resp.status_code == 200
        assert resp.get_json()["is_active"] is True

    def test_assign_learner_to_batch(self, client, auth_headers, sample_learner, sample_batch):
        resp = client.post(f"/api/admin/learners/{sample_learner.id}/batch", 
                          headers=auth_headers, json={"batch_id": sample_batch.id})
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["current_batch"]["id"] == sample_batch.id
        assert len(data["batch_history"]) == 1
        assert data["batch_history"][0]["is_active"] is True

    def test_assign_learner_already_has_active_batch_fails(self, client, auth_headers, sample_learner, sample_batch, db_session):
        # Assign first batch
        db_session.add(LearnerBatch(learner_id=sample_learner.id, batch_id=sample_batch.id, is_active=True))
        db_session.commit()
        
        # Create second batch
        batch2 = Batch(
            batch_name="Batch 2", course_name="Course",
            start_date=date.today(), end_date=date.today() + timedelta(days=30)
        )
        db_session.add(batch2)
        db_session.commit()
        
        # Try to assign second batch - should fail
        resp = client.post(f"/api/admin/learners/{sample_learner.id}/batch", 
                          headers=auth_headers, json={"batch_id": batch2.id})
        assert resp.status_code == 409
        data = resp.get_json()
        assert data["error"] == "Conflict"

    def test_assign_learner_invalid_batch(self, client, auth_headers, sample_learner):
        resp = client.post(f"/api/admin/learners/{sample_learner.id}/batch", 
                          headers=auth_headers, json={"batch_id": 99999})
        assert resp.status_code == 404

    def test_transfer_learner_success(self, client, auth_headers, sample_learner, sample_batch, db_session):
        # Assign initial batch
        db_session.add(LearnerBatch(learner_id=sample_learner.id, batch_id=sample_batch.id, is_active=True))
        db_session.commit()
        
        # Create new batch
        new_batch = Batch(
            batch_name="New Batch", course_name="Course",
            start_date=date.today(), end_date=date.today() + timedelta(days=30)
        )
        db_session.add(new_batch)
        db_session.commit()
        
        # Transfer
        resp = client.put(f"/api/admin/learners/{sample_learner.id}/transfer", 
                         headers=auth_headers, json={"new_batch_id": new_batch.id})
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["current_batch"]["id"] == new_batch.id
        assert len(data["batch_history"]) == 2
        
        # Old batch should be inactive in history
        old_entry = next(h for h in data["batch_history"] if h["batch_id"] == sample_batch.id)
        assert old_entry["is_active"] is False
        
        # New batch should be active
        new_entry = next(h for h in data["batch_history"] if h["batch_id"] == new_batch.id)
        assert new_entry["is_active"] is True

    def test_transfer_learner_no_active_batch_fails(self, client, auth_headers, sample_learner, db_session):
        new_batch = Batch(
            batch_name="New Batch", course_name="Course",
            start_date=date.today(), end_date=date.today() + timedelta(days=30)
        )
        db_session.add(new_batch)
        db_session.commit()
        
        resp = client.put(f"/api/admin/learners/{sample_learner.id}/transfer", 
                         headers=auth_headers, json={"new_batch_id": new_batch.id})
        assert resp.status_code == 409

    def test_transfer_learner_same_batch_fails(self, client, auth_headers, sample_learner, sample_batch, db_session):
        db_session.add(LearnerBatch(learner_id=sample_learner.id, batch_id=sample_batch.id, is_active=True))
        db_session.commit()
        
        resp = client.put(f"/api/admin/learners/{sample_learner.id}/transfer", 
                         headers=auth_headers, json={"new_batch_id": sample_batch.id})
        assert resp.status_code == 422

    def test_transfer_learner_invalid_batch_fails(self, client, auth_headers, sample_learner, sample_batch, db_session):
        db_session.add(LearnerBatch(learner_id=sample_learner.id, batch_id=sample_batch.id, is_active=True))
        db_session.commit()
        
        resp = client.put(f"/api/admin/learners/{sample_learner.id}/transfer", 
                         headers=auth_headers, json={"new_batch_id": 99999})
        assert resp.status_code == 404

    def test_transfer_preserves_history(self, client, auth_headers, sample_learner, db_session):
        # Create 3 batches
        batches = []
        for i in range(3):
            b = Batch(
                batch_name=f"Batch {i}", course_name="Course",
                start_date=date.today(), end_date=date.today() + timedelta(days=30)
            )
            db_session.add(b)
            batches.append(b)
        db_session.commit()
        
        # Assign batch 0
        db_session.add(LearnerBatch(learner_id=sample_learner.id, batch_id=batches[0].id, is_active=True))
        db_session.commit()
        
        # Transfer to batch 1
        resp = client.put(f"/api/admin/learners/{sample_learner.id}/transfer", 
                         headers=auth_headers, json={"new_batch_id": batches[1].id})
        assert resp.status_code == 200
        
        # Transfer to batch 2
        resp = client.put(f"/api/admin/learners/{sample_learner.id}/transfer", 
                         headers=auth_headers, json={"new_batch_id": batches[2].id})
        assert resp.status_code == 200
        
        data = resp.get_json()
        assert len(data["batch_history"]) == 3
        assert sum(1 for h in data["batch_history"] if h["is_active"]) == 1

    def test_learner_requires_admin(self, client, trainer_headers, learner_headers):
        resp = client.get("/api/admin/learners", headers=trainer_headers)
        assert resp.status_code == 403
        resp = client.post("/api/admin/learners", headers=learner_headers, json={})
        assert resp.status_code == 403


from app.models import User, UserRole, Batch, BatchStatus, LearnerBatch
from app.core.security import get_password_hash