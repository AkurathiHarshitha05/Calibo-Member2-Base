from flask import Blueprint, request, jsonify
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from datetime import date

from app.core.database import get_db
from app.models import User, UserRole, Batch, BatchStatus, TrainerBatch, LearnerBatch
from app.schemas import (
    BatchCreateSchema, BatchUpdateSchema, BatchResponseSchema,
    TrainerCreateSchema, TrainerUpdateSchema, TrainerResponseSchema,
    LearnerCreateSchema, LearnerUpdateSchema, LearnerResponseSchema,
    TrainerBatchAssignSchema, LearnerBatchAssignSchema, LearnerBatchTransferSchema,
    PageParamsSchema, PaginatedResponseSchema,
    ErrorResponseSchema
)

admin_bp = Blueprint("admin", __name__)


def get_db_session():
    return next(get_db())


def admin_required(fn):
    @jwt_required()
    def wrapper(*args, **kwargs):
        claims = get_jwt()
        if claims.get("role") != UserRole.ADMIN.value:
            return jsonify({"error": "Forbidden", "details": [{"message": "Admin access required"}]}), 403
        return fn(*args, **kwargs)
    wrapper.__name__ = fn.__name__
    return wrapper


# --- Batch Endpoints ---
@admin_bp.route("/batches", methods=["POST"])
@admin_required
def create_batch():
    schema = BatchCreateSchema()
    try:
        data = schema.load(request.get_json())
    except Exception as e:
        return jsonify({"error": "Validation Error", "details": [{"message": str(e)}]}), 400

    db = get_db_session()
    try:
        # Validate end_date > start_date
        if data["end_date"] <= data["start_date"]:
            return jsonify({"error": "Validation Error", "details": [{"field": "end_date", "message": "end_date must be after start_date"}]}), 422

        batch = Batch(
            batch_name=data["batch_name"],
            course_name=data["course_name"],
            start_date=data["start_date"],
            end_date=data["end_date"],
            status=BatchStatus.ACTIVE
        )
        db.add(batch)
        db.commit()
        db.refresh(batch)

        response_schema = BatchResponseSchema()
        batch_data = response_schema.dump(batch)
        batch_data["learner_count"] = 0
        batch_data["trainer_count"] = 0
        return jsonify(batch_data), 201
    finally:
        db.close()


@admin_bp.route("/batches", methods=["GET"])
@admin_required
def list_batches():
    # Separate pagination params from filter params
    pagination_args = {k: v for k, v in request.args.items() if k in ("page", "size")}
    page_schema = PageParamsSchema()
    try:
        params = page_schema.load(pagination_args)
    except Exception as e:
        return jsonify({"error": "Validation Error", "details": [{"message": str(e)}]}), 400

    db = get_db_session()
    try:
        query = select(Batch)

        # Filters
        status_filter = request.args.get("status")
        if status_filter:
            try:
                status_enum = BatchStatus(status_filter)
                query = query.where(Batch.status == status_enum)
            except ValueError:
                return jsonify({"error": "Validation Error", "details": [{"field": "status", "message": f"Invalid status: {status_filter}"}]}), 422

        course_name = request.args.get("course_name")
        if course_name:
            query = query.where(Batch.course_name.ilike(f"%{course_name}%"))

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total = db.execute(count_query).scalar() or 0

        # Paginate
        query = query.offset((params["page"] - 1) * params["size"]).limit(params["size"])
        batches = db.execute(query).scalars().all()

        # Add counts
        batch_responses = []
        for batch in batches:
            learner_count = db.execute(
                select(func.count(LearnerBatch.id)).where(
                    LearnerBatch.batch_id == batch.id, LearnerBatch.is_active == True
                )
            ).scalar() or 0
            trainer_count = db.execute(
                select(func.count(TrainerBatch.trainer_id)).where(TrainerBatch.batch_id == batch.id)
            ).scalar() or 0

            batch_resp = BatchResponseSchema().dump(batch)
            batch_resp["learner_count"] = learner_count
            batch_resp["trainer_count"] = trainer_count
            batch_responses.append(batch_resp)

        return jsonify({
            "items": batch_responses,
            "total": total,
            "page": params["page"],
            "size": params["size"],
            "pages": (total + params["size"] - 1) // params["size"] if total else 0
        })
    finally:
        db.close()


@admin_bp.route("/batches/<int:batch_id>", methods=["PATCH"])
@admin_required
def update_batch(batch_id):
    schema = BatchUpdateSchema()
    try:
        data = schema.load(request.get_json())
    except Exception as e:
        return jsonify({"error": "Validation Error", "details": [{"message": str(e)}]}), 400

    db = get_db_session()
    try:
        batch = db.execute(select(Batch).where(Batch.id == batch_id)).scalar_one_or_none()
        if not batch:
            return jsonify({"error": "Not Found", "details": [{"message": "Batch not found"}]}), 404

        update_data = {k: v for k, v in data.items() if v is not None}

        # Validate dates
        if "end_date" in update_data and "start_date" in update_data:
            if update_data["end_date"] <= update_data["start_date"]:
                return jsonify({"error": "Validation Error", "details": [{"field": "end_date", "message": "end_date must be after start_date"}]}), 422
        elif "end_date" in update_data and update_data["end_date"] <= batch.start_date:
            return jsonify({"error": "Validation Error", "details": [{"field": "end_date", "message": "end_date must be after start_date"}]}), 422
        elif "start_date" in update_data and update_data["start_date"] >= batch.end_date:
            return jsonify({"error": "Validation Error", "details": [{"field": "start_date", "message": "start_date must be before end_date"}]}), 422

        for field, value in update_data.items():
            setattr(batch, field, value)

        db.commit()
        db.refresh(batch)

        response_schema = BatchResponseSchema()
        return jsonify(response_schema.dump(batch))
    finally:
        db.close()


# --- Trainer Endpoints ---
@admin_bp.route("/trainers", methods=["POST"])
@admin_required
def create_trainer():
    schema = TrainerCreateSchema()
    try:
        data = schema.load(request.get_json())
    except Exception as e:
        return jsonify({"error": "Validation Error", "details": [{"message": str(e)}]}), 400

    db = get_db_session()
    try:
        # Check email uniqueness
        if db.execute(select(User).where(User.email == data["email"])).scalar_one_or_none():
            return jsonify({"error": "Conflict", "details": [{"message": "Email already registered"}]}), 409

        user = User(
            email=data["email"],
            password_hash=data["password"],  # Will be hashed in service
            role=UserRole.TRAINER,
            full_name=data["full_name"],
            mobile=data.get("mobile"),
        )
        # Hash password
        from app.core.security import get_password_hash
        user.password_hash = get_password_hash(data["password"])

        db.add(user)
        db.commit()
        db.refresh(user)

        response_schema = TrainerResponseSchema()
        trainer_data = response_schema.dump(user)
        trainer_data["assigned_batches"] = []
        return jsonify(trainer_data), 201
    finally:
        db.close()


@admin_bp.route("/trainers", methods=["GET"])
@admin_required
def list_trainers():
    page_schema = PageParamsSchema()
    try:
        params = page_schema.load(request.args)
    except Exception as e:
        return jsonify({"error": "Validation Error", "details": [{"message": str(e)}]}), 400

    db = get_db_session()
    try:
        query = select(User).where(User.role == UserRole.TRAINER)

        count_query = select(func.count()).select_from(query.subquery())
        total = db.execute(count_query).scalar() or 0

        query = query.offset((params["page"] - 1) * params["size"]).limit(params["size"])
        trainers = db.execute(query).scalars().all()

        trainer_responses = []
        for trainer in trainers:
            # Get assigned batches
            batch_result = db.execute(
                select(Batch).join(TrainerBatch).where(TrainerBatch.trainer_id == trainer.id)
            )
            batches = batch_result.scalars().all()

            trainer_resp = TrainerResponseSchema().dump(trainer)
            trainer_resp["assigned_batches"] = [BatchResponseSchema().dump(b) for b in batches]
            trainer_responses.append(trainer_resp)

        return jsonify({
            "items": trainer_responses,
            "total": total,
            "page": params["page"],
            "size": params["size"],
            "pages": (total + params["size"] - 1) // params["size"] if total else 0
        })
    finally:
        db.close()


@admin_bp.route("/trainers/<int:trainer_id>", methods=["PATCH"])
@admin_required
def update_trainer(trainer_id):
    schema = TrainerUpdateSchema()
    try:
        data = schema.load(request.get_json())
    except Exception as e:
        return jsonify({"error": "Validation Error", "details": [{"message": str(e)}]}), 400

    db = get_db_session()
    try:
        trainer = db.execute(
            select(User).where(User.id == trainer_id, User.role == UserRole.TRAINER)
        ).scalar_one_or_none()
        if not trainer:
            return jsonify({"error": "Not Found", "details": [{"message": "Trainer not found"}]}), 404

        update_data = {k: v for k, v in data.items() if v is not None}
        for field, value in update_data.items():
            setattr(trainer, field, value)

        db.commit()
        db.refresh(trainer)

        # Reload with batches
        batch_result = db.execute(
            select(Batch).join(TrainerBatch).where(TrainerBatch.trainer_id == trainer.id)
        )
        batches = batch_result.scalars().all()

        trainer_resp = TrainerResponseSchema().dump(trainer)
        trainer_resp["assigned_batches"] = [BatchResponseSchema().dump(b) for b in batches]
        return jsonify(trainer_resp)
    finally:
        db.close()


@admin_bp.route("/trainers/<int:trainer_id>/status", methods=["PATCH"])
@admin_required
def toggle_trainer_status(trainer_id):
    is_active = request.get_json().get("is_active")
    if is_active is None:
        return jsonify({"error": "Validation Error", "details": [{"message": "is_active is required"}]}), 400

    db = get_db_session()
    try:
        trainer = db.execute(
            select(User).where(User.id == trainer_id, User.role == UserRole.TRAINER)
        ).scalar_one_or_none()
        if not trainer:
            return jsonify({"error": "Not Found", "details": [{"message": "Trainer not found"}]}), 404

        trainer.is_active = is_active
        db.commit()
        db.refresh(trainer)

        batch_result = db.execute(
            select(Batch).join(TrainerBatch).where(TrainerBatch.trainer_id == trainer.id)
        )
        batches = batch_result.scalars().all()

        trainer_resp = TrainerResponseSchema().dump(trainer)
        trainer_resp["assigned_batches"] = [BatchResponseSchema().dump(b) for b in batches]
        return jsonify(trainer_resp)
    finally:
        db.close()


@admin_bp.route("/trainers/<int:trainer_id>/batches", methods=["POST"])
@admin_required
def assign_trainer_batches(trainer_id):
    schema = TrainerBatchAssignSchema()
    try:
        data = schema.load(request.get_json())
    except Exception as e:
        return jsonify({"error": "Validation Error", "details": [{"message": str(e)}]}), 400

    db = get_db_session()
    try:
        # Verify trainer exists
        trainer = db.execute(
            select(User).where(User.id == trainer_id, User.role == UserRole.TRAINER)
        ).scalar_one_or_none()
        if not trainer:
            return jsonify({"error": "Not Found", "details": [{"message": "Trainer not found"}]}), 404

        # Verify batches exist and are active
        batch_result = db.execute(
            select(Batch).where(Batch.id.in_(data["batch_ids"]), Batch.status == BatchStatus.ACTIVE)
        )
        batches = batch_result.scalars().all()
        if len(batches) != len(data["batch_ids"]):
            return jsonify({"error": "Not Found", "details": [{"message": "One or more batches not found or not active"}]}), 404

        # Add assignments (skip duplicates)
        for batch in batches:
            existing = db.execute(
                select(TrainerBatch).where(
                    TrainerBatch.trainer_id == trainer_id,
                    TrainerBatch.batch_id == batch.id
                )
            ).scalar_one_or_none()
            if not existing:
                db.add(TrainerBatch(trainer_id=trainer_id, batch_id=batch.id))

        db.commit()

        return jsonify([BatchResponseSchema().dump(b) for b in batches])
    finally:
        db.close()


# --- Learner Endpoints ---
@admin_bp.route("/learners", methods=["POST"])
@admin_required
def create_learner():
    schema = LearnerCreateSchema()
    try:
        data = schema.load(request.get_json())
    except Exception as e:
        return jsonify({"error": "Validation Error", "details": [{"message": str(e)}]}), 400

    db = get_db_session()
    try:
        # Check email uniqueness
        if db.execute(select(User).where(User.email == data["email"])).scalar_one_or_none():
            return jsonify({"error": "Conflict", "details": [{"message": "Email already registered"}]}), 409

        batch_id = data.get("batch_id")
        if batch_id:
            batch = db.execute(
                select(Batch).where(Batch.id == batch_id, Batch.status == BatchStatus.ACTIVE)
            ).scalar_one_or_none()
            if not batch:
                return jsonify({"error": "Not Found", "details": [{"message": "Batch not found or not active"}]}), 404

        from app.core.security import get_password_hash
        user = User(
            email=data["email"],
            password_hash=get_password_hash(data["password"]),
            role=UserRole.LEARNER,
            full_name=data["full_name"],
            mobile=data.get("mobile"),
        )
        db.add(user)
        db.flush()

        if batch_id:
            learner_batch = LearnerBatch(learner_id=user.id, batch_id=batch_id, is_active=True)
            db.add(learner_batch)

        db.commit()
        db.refresh(user)

        # Build current_batch and batch_history like list_learners does
        current_batch = None
        batch_history = []
        if batch_id:
            batch = db.execute(select(Batch).where(Batch.id == batch_id)).scalar_one_or_none()
            if batch:
                current_batch = BatchResponseSchema().dump(batch)
                batch_history = [{
                    "id": 1,  # will be set after flush
                    "batch_id": batch.id,
                    "batch_name": batch.batch_name,
                    "assignment_date": date.today().isoformat(),
                    "is_active": True
                }]
        elif user.learner_batches:
            for lb in user.learner_batches:
                batch = db.execute(select(Batch).where(Batch.id == lb.batch_id)).scalar_one_or_none()
                if batch:
                    batch_history.append({
                        "id": lb.id,
                        "batch_id": batch.id,
                        "batch_name": batch.batch_name,
                        "assignment_date": lb.assignment_date.isoformat() if lb.assignment_date else None,
                        "is_active": lb.is_active
                    })
            if batch_history:
                active_lb = next((lb for lb in batch_history if lb["is_active"]), None)
                if active_lb:
                    batch = db.execute(select(Batch).where(Batch.id == active_lb["batch_id"])).scalar_one_or_none()
                    if batch:
                        current_batch = BatchResponseSchema().dump(batch)

        response_schema = LearnerResponseSchema()
        learner_resp = response_schema.dump(user)
        learner_resp["current_batch"] = current_batch
        learner_resp["batch_history"] = batch_history
        return jsonify(learner_resp), 201
    finally:
        db.close()


@admin_bp.route("/learners", methods=["GET"])
@admin_required
def list_learners():
    page_schema = PageParamsSchema()
    try:
        params = page_schema.load(request.args)
    except Exception as e:
        return jsonify({"error": "Validation Error", "details": [{"message": str(e)}]}), 400

    db = get_db_session()
    try:
        query = select(User).where(User.role == UserRole.LEARNER)

        count_query = select(func.count()).select_from(query.subquery())
        total = db.execute(count_query).scalar() or 0

        query = query.offset((params["page"] - 1) * params["size"]).limit(params["size"])
        learners = db.execute(query).scalars().all()

        learner_responses = []
        for learner in learners:
            # Get current active batch
            current_lb = db.execute(
                select(LearnerBatch).where(
                    LearnerBatch.learner_id == learner.id,
                    LearnerBatch.is_active == True
                )
            ).scalar_one_or_none()
            current_batch = None
            if current_lb:
                batch = db.execute(select(Batch).where(Batch.id == current_lb.batch_id)).scalar_one_or_none()
                if batch:
                    current_batch = BatchResponseSchema().dump(batch)

            # Get batch history
            history = db.execute(
                select(LearnerBatch).where(LearnerBatch.learner_id == learner.id)
            ).scalars().all()

            batch_history = []
            for lb in history:
                batch = db.execute(select(Batch).where(Batch.id == lb.batch_id)).scalar_one_or_none()
                if batch:
                    batch_history.append({
                        "id": lb.id,
                        "batch_id": batch.id,
                        "batch_name": batch.batch_name,
                        "assignment_date": lb.assignment_date,
                        "is_active": lb.is_active
                    })

            learner_resp = LearnerResponseSchema().dump(learner)
            learner_resp["current_batch"] = current_batch
            learner_resp["batch_history"] = batch_history
            learner_responses.append(learner_resp)

        return jsonify({
            "items": learner_responses,
            "total": total,
            "page": params["page"],
            "size": params["size"],
            "pages": (total + params["size"] - 1) // params["size"] if total else 0
        })
    finally:
        db.close()


@admin_bp.route("/learners/<int:learner_id>", methods=["PATCH"])
@admin_required
def update_learner(learner_id):
    schema = LearnerUpdateSchema()
    try:
        data = schema.load(request.get_json())
    except Exception as e:
        return jsonify({"error": "Validation Error", "details": [{"message": str(e)}]}), 400

    db = get_db_session()
    try:
        learner = db.execute(
            select(User).where(User.id == learner_id, User.role == UserRole.LEARNER)
        ).scalar_one_or_none()
        if not learner:
            return jsonify({"error": "Not Found", "details": [{"message": "Learner not found"}]}), 404

        update_data = {k: v for k, v in data.items() if v is not None}
        for field, value in update_data.items():
            setattr(learner, field, value)

        db.commit()
        db.refresh(learner)

        # Reload with batch info
        return _get_learner_with_batches(learner_id, db)
    finally:
        db.close()


@admin_bp.route("/learners/<int:learner_id>/status", methods=["PATCH"])
@admin_required
def toggle_learner_status(learner_id):
    is_active = request.get_json().get("is_active")
    if is_active is None:
        return jsonify({"error": "Validation Error", "details": [{"message": "is_active is required"}]}), 400

    db = get_db_session()
    try:
        learner = db.execute(
            select(User).where(User.id == learner_id, User.role == UserRole.LEARNER)
        ).scalar_one_or_none()
        if not learner:
            return jsonify({"error": "Not Found", "details": [{"message": "Learner not found"}]}), 404

        learner.is_active = is_active
        db.commit()
        db.refresh(learner)

        return _get_learner_with_batches(learner_id, db)
    finally:
        db.close()


@admin_bp.route("/learners/<int:learner_id>/batch", methods=["POST"])
@admin_required
def assign_learner_batch(learner_id):
    schema = LearnerBatchAssignSchema()
    try:
        data = schema.load(request.get_json())
    except Exception as e:
        return jsonify({"error": "Validation Error", "details": [{"message": str(e)}]}), 400

    db = get_db_session()
    try:
        # Verify learner exists
        learner = db.execute(
            select(User).where(User.id == learner_id, User.role == UserRole.LEARNER)
        ).scalar_one_or_none()
        if not learner:
            return jsonify({"error": "Not Found", "details": [{"message": "Learner not found"}]}), 404

        # Check if learner already has active batch
        active_lb = db.execute(
            select(LearnerBatch).where(
                LearnerBatch.learner_id == learner_id,
                LearnerBatch.is_active == True
            )
        ).scalar_one_or_none()
        if active_lb:
            return jsonify({"error": "Conflict", "details": [{"message": "Learner already has an active batch"}]}), 409

        # Verify batch exists and is active
        batch = db.execute(
            select(Batch).where(Batch.id == data["batch_id"], Batch.status == BatchStatus.ACTIVE)
        ).scalar_one_or_none()
        if not batch:
            return jsonify({"error": "Not Found", "details": [{"message": "Batch not found or not active"}]}), 404

        learner_batch = LearnerBatch(learner_id=learner_id, batch_id=data["batch_id"], is_active=True)
        db.add(learner_batch)
        db.commit()

        return _get_learner_with_batches(learner_id, db)
    finally:
        db.close()


@admin_bp.route("/learners/<int:learner_id>/transfer", methods=["PUT"])
@admin_required
def transfer_learner(learner_id):
    schema = LearnerBatchTransferSchema()
    try:
        data = schema.load(request.get_json())
    except Exception as e:
        return jsonify({"error": "Validation Error", "details": [{"message": str(e)}]}), 400

    db = get_db_session()
    try:
        # Verify learner exists
        learner = db.execute(
            select(User).where(User.id == learner_id, User.role == UserRole.LEARNER)
        ).scalar_one_or_none()
        if not learner:
            return jsonify({"error": "Not Found", "details": [{"message": "Learner not found"}]}), 404

        # Get current active batch
        current_lb = db.execute(
            select(LearnerBatch).where(
                LearnerBatch.learner_id == learner_id,
                LearnerBatch.is_active == True
            )
        ).scalar_one_or_none()
        if not current_lb:
            return jsonify({"error": "Conflict", "details": [{"message": "Learner has no active batch to transfer from"}]}), 409

        if current_lb.batch_id == data["new_batch_id"]:
            return jsonify({"error": "Validation Error", "details": [{"message": "New batch must be different from current batch"}]}), 422

        # Verify new batch exists and is active
        new_batch = db.execute(
            select(Batch).where(Batch.id == data["new_batch_id"], Batch.status == BatchStatus.ACTIVE)
        ).scalar_one_or_none()
        if not new_batch:
            return jsonify({"error": "Not Found", "details": [{"message": "New batch not found or not active"}]}), 404

        # Transactional: deactivate old, activate new
        current_lb.is_active = False
        new_lb = LearnerBatch(learner_id=learner_id, batch_id=data["new_batch_id"], is_active=True)
        db.add(new_lb)
        db.commit()

        return _get_learner_with_batches(learner_id, db)
    finally:
        db.close()


def _get_learner_with_batches(learner_id: int, db):
    learner = db.execute(select(User).where(User.id == learner_id)).scalar_one()

    current_lb = db.execute(
        select(LearnerBatch).where(
            LearnerBatch.learner_id == learner_id,
            LearnerBatch.is_active == True
        )
    ).scalar_one_or_none()
    current_batch = None
    if current_lb:
        batch = db.execute(select(Batch).where(Batch.id == current_lb.batch_id)).scalar_one_or_none()
        if batch:
            current_batch = BatchResponseSchema().dump(batch)

    history = db.execute(
        select(LearnerBatch).where(LearnerBatch.learner_id == learner_id)
    ).scalars().all()

    batch_history = []
    for lb in history:
        batch = db.execute(select(Batch).where(Batch.id == lb.batch_id)).scalar_one_or_none()
        if batch:
            batch_history.append({
                "id": lb.id,
                "batch_id": batch.id,
                "batch_name": batch.batch_name,
                "assignment_date": lb.assignment_date,
                "is_active": lb.is_active
            })

    learner_resp = LearnerResponseSchema().dump(learner)
    learner_resp["current_batch"] = current_batch
    learner_resp["batch_history"] = batch_history
    return jsonify(learner_resp)