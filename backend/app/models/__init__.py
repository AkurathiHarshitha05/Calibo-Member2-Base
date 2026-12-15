import enum
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Date, DateTime, Boolean, Enum, ForeignKey, UniqueConstraint, Index
)
from sqlalchemy.orm import relationship

from app.core.database import Base


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    TRAINER = "trainer"
    LEARNER = "learner"


class BatchStatus(str, enum.Enum):
    ACTIVE = "active"
    COMPLETED = "completed"
    INACTIVE = "inactive"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), nullable=False, index=True)
    full_name = Column(String(100), nullable=False)
    mobile = Column(String(20), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    trainer_batches = relationship("TrainerBatch", back_populates="trainer", cascade="all, delete-orphan")
    learner_batches = relationship("LearnerBatch", back_populates="learner", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User(id={self.id}, email={self.email}, role={self.role})>"

    @property
    def current_batch(self):
        """Get the learner's current active batch."""
        if self.role != UserRole.LEARNER:
            return None
        for lb in self.learner_batches:
            if lb.is_active:
                return lb.batch
        return None


class Batch(Base):
    __tablename__ = "batches"

    id = Column(Integer, primary_key=True, autoincrement=True)
    batch_name = Column(String(100), nullable=False)
    course_name = Column(String(100), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    status = Column(Enum(BatchStatus), default=BatchStatus.ACTIVE, nullable=False)

    # Relationships
    trainer_batches = relationship("TrainerBatch", back_populates="batch", cascade="all, delete-orphan")
    learner_batches = relationship("LearnerBatch", back_populates="batch", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Batch(id={self.id}, name={self.batch_name}, status={self.status})>"


class TrainerBatch(Base):
    __tablename__ = "trainer_batches"

    trainer_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    batch_id = Column(Integer, ForeignKey("batches.id", ondelete="CASCADE"), primary_key=True)

    # Relationships
    trainer = relationship("User", back_populates="trainer_batches")
    batch = relationship("Batch", back_populates="trainer_batches")

    def __repr__(self):
        return f"<TrainerBatch(trainer_id={self.trainer_id}, batch_id={self.batch_id})>"


class LearnerBatch(Base):
    __tablename__ = "learner_batches"

    id = Column(Integer, primary_key=True, autoincrement=True)
    learner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    batch_id = Column(Integer, ForeignKey("batches.id", ondelete="CASCADE"), nullable=False)
    assignment_date = Column(Date, default=datetime.utcnow, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False, index=True)

    # Relationships
    learner = relationship("User", back_populates="learner_batches")
    batch = relationship("Batch", back_populates="learner_batches")

    # Composite index for active learner lookup
    __table_args__ = (
        Index("ix_learner_batches_learner_active", "learner_id", "is_active"),
    )

    def __repr__(self):
        return f"<LearnerBatch(id={self.id}, learner_id={self.learner_id}, batch_id={self.batch_id}, active={self.is_active})>"