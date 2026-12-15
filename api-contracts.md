# Admin Module — API Contracts

**Version:** 1.0.0  
**Last Updated:** 2026-12-12  
**Owner:** Member 2  
**Base URL:** `/api/admin`  
**Authentication:** Bearer token (JWT) with `role: "admin"` claim

---

## Conventions

- All endpoints require `Authorization: Bearer <access_token>` header
- Request/Response bodies are JSON
- Date format: `YYYY-MM-DD` (ISO 8601)
- Datetime format: `YYYY-MM-DDTHH:MM:SS.mmmmmm` (ISO 8601)
- Pagination: `page` (1-indexed), `size` (max 100)
- Error responses follow `ErrorResponseSchema`

### HTTP Status Codes

| Code | Meaning |
|------|---------|
| 200 | Success (GET, PATCH) |
| 201 | Created (POST) |
| 400 | Bad Request (malformed JSON) |
| 401 | Unauthorized (missing/invalid token) |
| 403 | Forbidden (non-admin role) |
| 404 | Not Found |
| 409 | Conflict (duplicate email, duplicate assignment) |
| 422 | Unprocessable Entity (validation failed) |
| 500 | Internal Server Error |

### Error Response Format

```json
{
  "error": "Validation Error",
  "details": [
    {"field": "email", "message": "Invalid email format"},
    {"field": "end_date", "message": "end_date must be after start_date"}
  ]
}
```

---

## Batch Management

### Create Batch
**POST** `/api/admin/batches`

**Request:**
```json
{
  "batch_name": "string (1-100 chars, required)",
  "course_name": "string (1-100 chars, required)",
  "start_date": "date (YYYY-MM-DD, required)",
  "end_date": "date (YYYY-MM-DD, required, must be > start_date)"
}
```

**Response (201):**
```json
{
  "id": "integer",
  "batch_name": "string",
  "course_name": "string",
  "start_date": "date",
  "end_date": "date",
  "status": "active|completed|inactive",
  "learner_count": 0,
  "trainer_count": 0
}
```

---

### List Batches
**GET** `/api/admin/batches`

**Query Parameters:**
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| page | integer | 1 | Page number (≥1) |
| size | integer | 20 | Page size (1-100) |
| status | string | - | Filter: active, completed, inactive |
| course_name | string | - | Partial match search |

**Response (200):**
```json
{
  "items": [
    {
      "id": "integer",
      "batch_name": "string",
      "course_name": "string",
      "start_date": "date",
      "end_date": "date",
      "status": "active|completed|inactive",
      "learner_count": "integer",
      "trainer_count": "integer"
    }
  ],
  "total": "integer",
  "page": "integer",
  "size": "integer",
  "pages": "integer"
}
```

---

### Update Batch
**PATCH** `/api/admin/batches/{id}`

**Request (all fields optional):**
```json
{
  "batch_name": "string (1-100 chars)",
  "course_name": "string (1-100 chars)",
  "start_date": "date (YYYY-MM-DD)",
  "end_date": "date (YYYY-MM-DD)",
  "status": "active|completed|inactive"
}
```

**Response (200):** Same as Create Batch response

---

## Trainer Management

### Register Trainer
**POST** `/api/admin/trainers`

**Request:**
```json
{
  "email": "string (email, required, unique)",
  "password": "string (8-100 chars, required)",
  "full_name": "string (1-100 chars, required)",
  "mobile": "string (max 20 chars, optional)"
}
```

**Response (201):**
```json
{
  "id": "integer",
  "email": "string",
  "full_name": "string",
  "mobile": "string|null",
  "role": "trainer",
  "is_active": true,
  "created_at": "datetime",
  "assigned_batches": []
}
```

---

### List Trainers
**GET** `/api/admin/trainers`

**Query Parameters:**
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| page | integer | 1 | Page number (≥1) |
| size | integer | 20 | Page size (1-100) |

**Response (200):**
```json
{
  "items": [
    {
      "id": "integer",
      "email": "string",
      "full_name": "string",
      "mobile": "string|null",
      "role": "trainer",
      "is_active": "boolean",
      "created_at": "datetime",
      "assigned_batches": [
        {"id": "integer", "batch_name": "string", ...}
      ]
    }
  ],
  "total": "integer",
  "page": "integer",
  "size": "integer",
  "pages": "integer"
}
```

---

### Update Trainer
**PATCH** `/api/admin/trainers/{id}`

**Request (all fields optional):**
```json
{
  "full_name": "string (1-100 chars)",
  "mobile": "string (max 20 chars)",
  "is_active": "boolean"
}
```

**Response (200):** Same as Register Trainer response

---

### Toggle Trainer Status
**PATCH** `/api/admin/trainers/{id}/status`

**Request:**
```json
{
  "is_active": "boolean (required)"
}
```

**Response (200):** Same as Register Trainer response

---

### Assign Batches to Trainer
**POST** `/api/admin/trainers/{id}/batches`

**Request:**
```json
{
  "batch_ids": "array[integer] (min 1, required)"
}
```

**Response (200):**
```json
[
  {"id": "integer", "batch_name": "string", ...}
]
```

---

## Learner Management

### Register Learner
**POST** `/api/admin/learners`

**Request:**
```json
{
  "email": "string (email, required, unique)",
  "password": "string (8-100 chars, required)",
  "full_name": "string (1-100 chars, required)",
  "mobile": "string (max 20 chars, optional)",
  "batch_id": "integer (optional)"
}
```

**Response (201):**
```json
{
  "id": "integer",
  "email": "string",
  "full_name": "string",
  "mobile": "string|null",
  "role": "learner",
  "is_active": true,
  "created_at": "datetime",
  "current_batch": {"id": "integer", "batch_name": "string", ...} | null,
  "batch_history": []
}
```

---

### List Learners
**GET** `/api/admin/learners`

**Query Parameters:**
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| page | integer | 1 | Page number (≥1) |
| size | integer | 20 | Page size (1-100) |

**Response (200):**
```json
{
  "items": [
    {
      "id": "integer",
      "email": "string",
      "full_name": "string",
      "mobile": "string|null",
      "role": "learner",
      "is_active": "boolean",
      "created_at": "datetime",
      "current_batch": {"id": "integer", "batch_name": "string", ...} | null,
      "batch_history": [
        {"id": "integer", "batch_id": "integer", "batch_name": "string", "assignment_date": "date", "is_active": "boolean"}
      ]
    }
  ],
  "total": "integer",
  "page": "integer",
  "size": "integer",
  "pages": "integer"
}
```

---

### Update Learner
**PATCH** `/api/admin/learners/{id}`

**Request (all fields optional):**
```json
{
  "full_name": "string (1-100 chars)",
  "mobile": "string (max 20 chars)",
  "is_active": "boolean"
}
```

**Response (200):** Same as Register Learner response

---

### Toggle Learner Status
**PATCH** `/api/admin/learners/{id}/status`

**Request:**
```json
{
  "is_active": "boolean (required)"
}
```

**Response (200):** Same as Register Learner response

---

### Assign Learner to Batch
**POST** `/api/admin/learners/{id}/batch`

**Request:**
```json
{
  "batch_id": "integer (required)"
}
```

**Validation:** Learner must not have an active batch

**Response (200):** Same as Register Learner response

---

### Transfer Learner to New Batch
**PUT** `/api/admin/learners/{id}/transfer`

**Request:**
```json
{
  "new_batch_id": "integer (required, must be different from current)"
}
```

**Behavior:** Transactional — deactivates current batch assignment, creates new active assignment, preserves history

**Response (200):** Same as Register Learner response

---

## Authentication Endpoints (Reference)

**POST** `/api/auth/login` — Login (returns access + refresh tokens)  
**POST** `/api/auth/refresh` — Refresh access token  
**POST** `/api/auth/register/trainer` — Public trainer registration  
**POST** `/api/auth/register/learner` — Public learner registration

---

## Notes for Other Members

### Member 3 (Trainer Attendance)
- References: `batches.id`, `users.id` (trainer), `users.id` (learner)
- Will need attendance table with learner_id, batch_id, date, status

### Member 4 (Learner Leave)
- References: `users.id` (learner), `batches.id`
- Will need leave table with learner_id, batch_id, dates, status

### Member 5 (Reports/Dashboards)
- References: All admin tables + attendance + leave
- Attendance formula: (Present + Late) / countable_working_days × 100
- Exclude approved leave & holidays from countable days

### Database Migration
```bash
# Run in project root
alembic upgrade head
```

Tables created: `users`, `batches`, `trainer_batches`, `learner_batches`

Indexes: `users.email` (unique), `users.role`, `learner_batches(learner_id, is_active)`, `trainer_batches.trainer_id`