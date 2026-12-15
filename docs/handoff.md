# Member 2 — Documentation & Team Handoff

**Owner:** Member 2  
**Module:** Admin — Batch, Trainer & Learner Management  
**Stack:** Flask 3.0 + SQLAlchemy 2.0 + Marshmallow + `flask-jwt-extended` (Backend) | React 18 + Vite (Frontend)

---

## 1. Running Locally

### Backend (`backend/`)
```bash
cd /home/luffy/Documents/Obsidian_Valut/calibo/backend
./venv/bin/python run.py
# Runs on http://localhost:8000 (health check: GET /health)
```

### Backend Tests
```bash
cd /home/luffy/Documents/Obsidian_Valut/calibo/backend
./venv/bin/pytest -q
# Verified: 65 passed (auth/RBAC, batch CRUD, trainer CRUD/assign, learner CRUD/assign/transfer)
```

### Frontend (`frontend/`)
```bash
cd /home/luffy/Documents/Obsidian_Valut/calibo/frontend
npm install
npm run dev      # Dev server on http://localhost:5173 (proxies /api -> localhost:8000)
npm run build    # Production bundle in frontend/dist/
```

---

## 2. Database Schema & Notes for Members 3, 4, 5

Tables created by `app.core.database.init_db()` (`Base.metadata.create_all`):
- `users`: `id`, `email` (unique indexed), `password_hash` (sha256_crypt via passlib), `role` (`admin` | `trainer` | `learner`, indexed), `full_name`, `mobile`, `is_active`, `created_at`
- `batches`: `id`, `batch_name`, `course_name`, `start_date`, `end_date`, `status` (`active` | `completed` | `inactive`), `created_at`
- `trainer_batches`: `id`, `trainer_id` (indexed FK -> `users.id`), `batch_id` (FK -> `batches.id`), `assigned_at`
- `learner_batches`: `id`, `learner_id` (FK -> `users.id`), `batch_id` (FK -> `batches.id`), `assignment_date`, `is_active` (composite index `(learner_id, is_active)`)

### Integration Points
- **Member 3 (Trainer Attendance):** Reference `batches.id`, `users.id` (trainer & learner). Check `learner.is_active == True` and `learner_batches.is_active == True` before marking attendance.
- **Member 4 (Learner Leave):** Reference `users.id` (learner) and `batches.id`.
- **Member 5 (Reports & Dashboards):** Aggregate across `batches`, `learner_batches`, attendance, and leave tables.

---

## 3. Known Limitations & Next Steps

1. **Migrations:** Currently uses SQLAlchemy `Base.metadata.create_all()` on startup (`init_db()`). Before adding Member 3/4 tables in shared production DB, initialize Alembic (`alembic init`) for versioned migrations.
2. **Dashboard Attendance/Leave KPIs:** The Admin Dashboard currently displays live Batch, Trainer, and Learner counts. Today's attendance and pending leave counts should be wired once Member 3 & 4 endpoints are live.
3. **Admin Seeding:** No default admin account is auto-seeded in `init_db()`; insert an initial `role='admin'` user via SQLAlchemy/script before logging into the Admin Portal.
4. **Auth Sign-off & PR:** Pending Member 1 sign-off on RBAC contract (`1.4`), team PR review/merge (`6.4`), and team demo (`6.5`).
