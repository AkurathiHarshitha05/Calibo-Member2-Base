from datetime import date, datetime
from typing import Optional, List
from marshmallow import Schema, fields, validate, validates, ValidationError, post_load
from enum import Enum


class UserRole(str, Enum):
    ADMIN = "admin"
    TRAINER = "trainer"
    LEARNER = "learner"


class BatchStatus(str, Enum):
    ACTIVE = "active"
    COMPLETED = "completed"
    INACTIVE = "inactive"


# --- Base Schemas ---

class UserBaseSchema(Schema):
    email = fields.Email(required=True)
    full_name = fields.String(required=True, validate=validate.Length(min=1, max=100))
    mobile = fields.String(required=False, allow_none=True, validate=validate.Length(max=20))
    role = fields.String(required=True, validate=validate.OneOf([r.value for r in UserRole]))


class UserCreateSchema(UserBaseSchema):
    password = fields.String(required=True, validate=validate.Length(min=8, max=100), load_only=True)


class UserUpdateSchema(Schema):
    full_name = fields.String(required=False, allow_none=True, validate=validate.Length(min=1, max=100))
    mobile = fields.String(required=False, allow_none=True, validate=validate.Length(max=20))
    is_active = fields.Boolean(required=False)


class UserResponseSchema(UserBaseSchema):
    id = fields.Integer(dump_only=True)
    is_active = fields.Boolean(dump_only=True)
    created_at = fields.DateTime(dump_only=True)
    role = fields.Method("get_role", dump_only=True)

    def get_role(self, obj):
        return obj.role.value if hasattr(obj.role, 'value') else obj.role


class UserListResponseSchema(UserResponseSchema):
    current_batch = fields.String(required=False, allow_none=True)


# --- Batch Schemas ---

class BatchBaseSchema(Schema):
    batch_name = fields.String(required=True, validate=validate.Length(min=1, max=100))
    course_name = fields.String(required=True, validate=validate.Length(min=1, max=100))
    start_date = fields.Date(required=True)
    end_date = fields.Date(required=True)

    @validates("end_date")
    def validate_end_date(self, value):
        if "start_date" in self.context and value <= self.context["start_date"]:
            raise ValidationError("end_date must be after start_date")


class BatchCreateSchema(BatchBaseSchema):
    pass


class BatchUpdateSchema(Schema):
    batch_name = fields.String(required=False, allow_none=True, validate=validate.Length(min=1, max=100))
    course_name = fields.String(required=False, allow_none=True, validate=validate.Length(min=1, max=100))
    start_date = fields.Date(required=False, allow_none=True)
    end_date = fields.Date(required=False, allow_none=True)
    status = fields.String(required=False, allow_none=True, validate=validate.OneOf([s.value for s in BatchStatus]))


class BatchResponseSchema(BatchBaseSchema):
    id = fields.Integer(dump_only=True)
    status = fields.Method("get_status", dump_only=True)
    learner_count = fields.Integer(dump_only=True, missing=0)
    trainer_count = fields.Integer(dump_only=True, missing=0)

    def get_status(self, obj):
        return obj.status.value if hasattr(obj.status, 'value') else obj.status


# --- Trainer Schemas ---

class TrainerCreateSchema(UserCreateSchema):
    role = fields.String(dump_only=True, default=UserRole.TRAINER.value)


class TrainerUpdateSchema(UserUpdateSchema):
    pass


class TrainerResponseSchema(UserResponseSchema):
    assigned_batches = fields.List(fields.Nested(BatchResponseSchema), dump_only=True)


# --- Learner Schemas ---

class LearnerCreateSchema(UserCreateSchema):
    role = fields.String(dump_only=True, default=UserRole.LEARNER.value)
    batch_id = fields.Integer(required=False, allow_none=True)


class LearnerUpdateSchema(UserUpdateSchema):
    pass


class LearnerBatchHistorySchema(Schema):
    id = fields.Integer(dump_only=True)
    batch_id = fields.Integer(dump_only=True)
    batch_name = fields.String(dump_only=True)
    assignment_date = fields.Date(dump_only=True)
    is_active = fields.Boolean(dump_only=True)


class LearnerResponseSchema(UserResponseSchema):
    current_batch = fields.Nested(BatchResponseSchema, required=False, allow_none=True)
    batch_history = fields.List(fields.Nested(LearnerBatchHistorySchema), dump_only=True)


# --- Assignment Schemas ---

class TrainerBatchAssignSchema(Schema):
    batch_ids = fields.List(fields.Integer(), required=True, validate=validate.Length(min=1))


class LearnerBatchAssignSchema(Schema):
    batch_id = fields.Integer(required=True)


class LearnerBatchTransferSchema(Schema):
    new_batch_id = fields.Integer(required=True)


# --- Pagination ---

class PageParamsSchema(Schema):
    page = fields.Integer(required=False, missing=1, validate=validate.Range(min=1))
    size = fields.Integer(required=False, missing=20, validate=validate.Range(min=1, max=100))
    status = fields.String(required=False, allow_none=True)
    course_name = fields.String(required=False, allow_none=True)

    class Meta:
        unknown = "exclude"


class PaginatedResponseSchema(Schema):
    items = fields.List(fields.Nested(Schema), dump_only=True)
    total = fields.Integer(dump_only=True)
    page = fields.Integer(dump_only=True)
    size = fields.Integer(dump_only=True)
    pages = fields.Integer(dump_only=True)


# --- Auth Schemas ---

class TokenSchema(Schema):
    access_token = fields.String(dump_only=True)
    refresh_token = fields.String(dump_only=True)
    token_type = fields.String(dump_only=True, default="bearer")


class LoginRequestSchema(Schema):
    email = fields.Email(required=True)
    password = fields.String(required=True)


# --- Error Response ---

class ErrorDetailSchema(Schema):
    field = fields.String(required=False, allow_none=True)
    message = fields.String(required=True)


class ErrorResponseSchema(Schema):
    error = fields.String(required=True)
    details = fields.List(fields.Nested(ErrorDetailSchema), dump_only=True)