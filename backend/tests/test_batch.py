import pytest
from datetime import date, timedelta


@pytest.mark.usefixtures("db_session")
class TestBatchAPI:
    """Tests for Batch CRUD endpoints."""

    def test_create_batch_success(self, client, auth_headers):
        resp = client.post("/api/admin/batches", headers=auth_headers, json={
            "batch_name": "New Batch",
            "course_name": "Data Science",
            "start_date": date.today().isoformat(),
            "end_date": (date.today() + timedelta(days=90)).isoformat()
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["batch_name"] == "New Batch"
        assert data["course_name"] == "Data Science"
        assert data["status"] == "active"
        assert data["learner_count"] == 0
        assert data["trainer_count"] == 0
        assert "id" in data

    def test_create_batch_invalid_dates(self, client, auth_headers):
        """end_date must be after start_date."""
        resp = client.post("/api/admin/batches", headers=auth_headers, json={
            "batch_name": "Invalid Batch",
            "course_name": "Test",
            "start_date": (date.today() + timedelta(days=10)).isoformat(),
            "end_date": date.today().isoformat()
        })
        assert resp.status_code == 422
        data = resp.get_json()
        assert data["error"] == "Validation Error"
        assert any("end_date" in d.get("field", "") for d in data["details"])

    def test_create_batch_missing_fields(self, client, auth_headers):
        resp = client.post("/api/admin/batches", headers=auth_headers, json={
            "batch_name": "Incomplete"
        })
        assert resp.status_code == 400
        data = resp.get_json()
        assert data["error"] == "Validation Error"

    def test_create_batch_requires_admin(self, client, trainer_headers, learner_headers):
        payload = {
            "batch_name": "Test", "course_name": "Test",
            "start_date": date.today().isoformat(),
            "end_date": (date.today() + timedelta(days=30)).isoformat()
        }
        resp = client.post("/api/admin/batches", headers=trainer_headers, json=payload)
        assert resp.status_code == 403
        resp = client.post("/api/admin/batches", headers=learner_headers, json=payload)
        assert resp.status_code == 403

    def test_list_batches_empty(self, client, auth_headers):
        resp = client.get("/api/admin/batches", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["items"] == []
        assert data["total"] == 0
        assert data["page"] == 1

    def test_list_batches_with_data(self, client, auth_headers, sample_batch):
        resp = client.get("/api/admin/batches", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["total"] == 1
        assert len(data["items"]) == 1
        assert data["items"][0]["batch_name"] == "Test Batch"

    def test_list_batches_pagination(self, client, auth_headers, db_session):
        for i in range(25):
            batch = Batch(
                batch_name=f"Batch {i}", course_name="Course",
                start_date=date.today(), end_date=date.today() + timedelta(days=30)
            )
            db_session.add(batch)
        db_session.commit()
        
        resp = client.get("/api/admin/batches?page=1&size=10", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert len(data["items"]) == 10
        assert data["page"] == 1
        assert data["size"] == 10
        assert data["total"] == 25

    def test_list_batches_filter_status(self, client, auth_headers, db_session, sample_batch):
        # Add completed batch
        completed = Batch(
            batch_name="Completed Batch", course_name="Course",
            start_date=date.today() - timedelta(days=60),
            end_date=date.today() - timedelta(days=1),
            status=BatchStatus.COMPLETED
        )
        db_session.add(completed)
        db_session.commit()
        
        resp = client.get("/api/admin/batches?status=active", headers=auth_headers)
        data = resp.get_json()
        assert all(b["status"] == "active" for b in data["items"])
        
        resp = client.get("/api/admin/batches?status=completed", headers=auth_headers)
        data = resp.get_json()
        assert all(b["status"] == "completed" for b in data["items"])

    def test_list_batches_filter_course_name(self, client, auth_headers, db_session):
        batch1 = Batch(
            batch_name="Batch A", course_name="Python Basics",
            start_date=date.today(), end_date=date.today() + timedelta(days=30)
        )
        batch2 = Batch(
            batch_name="Batch B", course_name="Python Advanced",
            start_date=date.today(), end_date=date.today() + timedelta(days=30)
        )
        db_session.add_all([batch1, batch2])
        db_session.commit()
        
        resp = client.get("/api/admin/batches?course_name=Basics", headers=auth_headers)
        data = resp.get_json()
        assert data["total"] == 1
        assert data["items"][0]["course_name"] == "Python Basics"

    def test_update_batch_success(self, client, auth_headers, sample_batch):
        resp = client.patch(f"/api/admin/batches/{sample_batch.id}", headers=auth_headers, json={
            "batch_name": "Updated Batch Name",
            "status": "completed"
        })
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["batch_name"] == "Updated Batch Name"
        assert data["status"] == "completed"

    def test_update_batch_not_found(self, client, auth_headers):
        resp = client.patch("/api/admin/batches/99999", headers=auth_headers, json={
            "batch_name": "Doesn't matter"
        })
        assert resp.status_code == 404

    def test_update_batch_invalid_dates(self, client, auth_headers, sample_batch, db_session):
        # Create another batch to test date conflicts
        other = Batch(
            batch_name="Other", course_name="Course",
            start_date=date.today() + timedelta(days=10),
            end_date=date.today() + timedelta(days=40)
        )
        db_session.add(other)
        db_session.commit()
        
        # Try to set end_date before start_date
        resp = client.patch(f"/api/admin/batches/{sample_batch.id}", headers=auth_headers, json={
            "end_date": (date.today() - timedelta(days=1)).isoformat()
        })
        assert resp.status_code == 422

    def test_batch_includes_counts(self, client, auth_headers, sample_batch, sample_trainer, sample_learner, db_session):
        # Assign trainer and learner
        db_session.add_all([
            TrainerBatch(trainer_id=sample_trainer.id, batch_id=sample_batch.id),
            LearnerBatch(learner_id=sample_learner.id, batch_id=sample_batch.id, is_active=True)
        ])
        db_session.commit()
        
        resp = client.get("/api/admin/batches", headers=auth_headers)
        data = resp.get_json()
        batch = data["items"][0]
        assert batch["trainer_count"] == 1
        assert batch["learner_count"] == 1


# Import models at bottom to avoid circular imports
from app.models import Batch, BatchStatus, TrainerBatch, LearnerBatch