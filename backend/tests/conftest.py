import os
import sys
import pytest
from datetime import date, timedelta

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_calibo.db")
os.environ.setdefault("SECRET_KEY", "test-secret-key-min-32-chars-long-enough")
os.environ.setdefault("JWT_SECRET_KEY", "test-jwt-secret-key-min-32-chars-long-enough")
os.environ.setdefault("DEBUG", "true")

from app import create_app
from app.core.database import Base, engine, SessionLocal, get_db
from app.models import User, UserRole, Batch, BatchStatus, TrainerBatch, LearnerBatch
from app.core.security import get_password_hash


@pytest.fixture(scope="session")
def app():
    app = create_app()
    app.config["TESTING"] = True
    yield app


@pytest.fixture(scope="function")
def db_session(app):
    """Create a fresh database for each test."""
    with app.app_context():
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        
        # Create test users
        db = SessionLocal()
        try:
            admin = User(
                email="admin@calibo.com",
                password_hash=get_password_hash("admin123"),
                role=UserRole.ADMIN,
                full_name="Admin User",
            )
            trainer = User(
                email="trainer@calibo.com",
                password_hash=get_password_hash("trainer123"),
                role=UserRole.TRAINER,
                full_name="Trainer User",
            )
            learner = User(
                email="learner@calibo.com",
                password_hash=get_password_hash("learner123"),
                role=UserRole.LEARNER,
                full_name="Learner User",
            )
            db.add_all([admin, trainer, learner])
            db.commit()
        finally:
            db.close()
        
        # Return a new session for the test
        session = SessionLocal()
        yield session
        session.close()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def admin_token(client):
    resp = client.post("/api/auth/login", json={
        "email": "admin@calibo.com",
        "password": "admin123"
    })
    return resp.get_json()["access_token"]


@pytest.fixture
def trainer_token(client):
    resp = client.post("/api/auth/login", json={
        "email": "trainer@calibo.com",
        "password": "trainer123"
    })
    return resp.get_json()["access_token"]


@pytest.fixture
def learner_token(client):
    resp = client.post("/api/auth/login", json={
        "email": "learner@calibo.com",
        "password": "learner123"
    })
    return resp.get_json()["access_token"]


@pytest.fixture
def auth_headers(admin_token):
    return {"Authorization": f"Bearer {admin_token}"}


@pytest.fixture
def trainer_headers(trainer_token):
    return {"Authorization": f"Bearer {trainer_token}"}


@pytest.fixture
def learner_headers(learner_token):
    return {"Authorization": f"Bearer {learner_token}"}


@pytest.fixture
def sample_batch(db_session):
    batch = Batch(
        batch_name="Test Batch",
        course_name="Python Fundamentals",
        start_date=date.today(),
        end_date=date.today() + timedelta(days=60),
        status=BatchStatus.ACTIVE
    )
    db_session.add(batch)
    db_session.commit()
    db_session.refresh(batch)
    return batch


@pytest.fixture
def sample_trainer(db_session):
    trainer = User(
        email="trainer1@calibo.com",
        password_hash=get_password_hash("password123"),
        role=UserRole.TRAINER,
        full_name="Trainer One",
        mobile="9876543210"
    )
    db_session.add(trainer)
    db_session.commit()
    db_session.refresh(trainer)
    return trainer


@pytest.fixture
def sample_learner(db_session):
    learner = User(
        email="learner1@calibo.com",
        password_hash=get_password_hash("password123"),
        role=UserRole.LEARNER,
        full_name="Learner One",
        mobile="9876543211"
    )
    db_session.add(learner)
    db_session.commit()
    db_session.refresh(learner)
    return learner