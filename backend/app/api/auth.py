from flask import Blueprint, request, jsonify, current_app
from sqlalchemy import select
from flask_jwt_extended import (
    create_access_token, create_refresh_token, jwt_required,
    get_jwt_identity, get_jwt
)

from app.core.database import get_db
from app.core.security import verify_password, get_password_hash
from app.models import User, UserRole
from app.schemas import (
    LoginRequestSchema, TokenSchema,
    TrainerCreateSchema, LearnerCreateSchema,
    TrainerResponseSchema, LearnerResponseSchema,
    ErrorResponseSchema
)

auth_bp = Blueprint("auth", __name__)


def get_db_session():
    return next(get_db())


@auth_bp.route("/login", methods=["POST"])
def login():
    schema = LoginRequestSchema()
    try:
        data = schema.load(request.get_json())
    except Exception as e:
        return jsonify({"error": "Validation Error", "details": [{"message": str(e)}]}), 400

    db = get_db_session()
    try:
        stmt = select(User).where(User.email == data["email"])
        user = db.execute(stmt).scalar_one_or_none()

        if not user or not verify_password(data["password"], user.password_hash):
            return jsonify({"error": "Unauthorized", "details": [{"message": "Incorrect email or password"}]}), 401

        if not user.is_active:
            return jsonify({"error": "Forbidden", "details": [{"message": "Account is deactivated"}]}), 403

        token_data = {"sub": str(user.id), "role": user.role.value}
        access_token = create_access_token(identity=user.id, additional_claims=token_data)
        refresh_token = create_refresh_token(identity=user.id, additional_claims=token_data)

        return jsonify({
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer"
        })
    finally:
        db.close()


@auth_bp.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh():
    current_user_id = get_jwt_identity()
    db = get_db_session()
    try:
        stmt = select(User).where(User.id == current_user_id)
        user = db.execute(stmt).scalar_one_or_none()

        if not user or not user.is_active:
            return jsonify({"error": "Unauthorized", "details": [{"message": "User not found or inactive"}]}), 401

        token_data = {"sub": str(user.id), "role": user.role.value}
        access_token = create_access_token(identity=user.id, additional_claims=token_data)
        new_refresh_token = create_refresh_token(identity=user.id, additional_claims=token_data)

        return jsonify({
            "access_token": access_token,
            "refresh_token": new_refresh_token,
            "token_type": "bearer"
        })
    finally:
        db.close()


@auth_bp.route("/register/trainer", methods=["POST"])
def register_trainer():
    schema = TrainerCreateSchema()
    try:
        data = schema.load(request.get_json())
    except Exception as e:
        return jsonify({"error": "Validation Error", "details": [{"message": str(e)}]}), 400

    db = get_db_session()
    try:
        # Check email uniqueness
        stmt = select(User).where(User.email == data["email"])
        if db.execute(stmt).scalar_one_or_none():
            return jsonify({"error": "Conflict", "details": [{"message": "Email already registered"}]}), 409

        user = User(
            email=data["email"],
            password_hash=get_password_hash(data["password"]),
            role=UserRole.TRAINER,
            full_name=data["full_name"],
            mobile=data.get("mobile"),
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        response_schema = TrainerResponseSchema()
        return jsonify(response_schema.dump(user)), 201
    finally:
        db.close()


@auth_bp.route("/register/learner", methods=["POST"])
def register_learner():
    schema = LearnerCreateSchema()
    try:
        data = schema.load(request.get_json())
    except Exception as e:
        return jsonify({"error": "Validation Error", "details": [{"message": str(e)}]}), 400

    db = get_db_session()
    try:
        # Check email uniqueness
        stmt = select(User).where(User.email == data["email"])
        if db.execute(stmt).scalar_one_or_none():
            return jsonify({"error": "Conflict", "details": [{"message": "Email already registered"}]}), 409

        # Check batch if provided
        batch_id = data.get("batch_id")
        if batch_id:
            from app.models import Batch, BatchStatus
            stmt = select(Batch).where(Batch.id == batch_id, Batch.status == BatchStatus.ACTIVE)
            if not db.execute(stmt).scalar_one_or_none():
                return jsonify({"error": "Not Found", "details": [{"message": "Batch not found or not active"}]}), 404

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
            from app.models import LearnerBatch
            learner_batch = LearnerBatch(learner_id=user.id, batch_id=batch_id, is_active=True)
            db.add(learner_batch)

        db.commit()
        db.refresh(user)

        response_schema = LearnerResponseSchema()
        return jsonify(response_schema.dump(user)), 201
    finally:
        db.close()