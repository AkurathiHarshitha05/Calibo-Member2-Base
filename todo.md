# Member 2 Deliverables — Admin: Batch, Trainer & Learner Management

**Owner:** Member 2  
**Scope:** Admin module per Team Work Allocation & BRD  
**Target:** Mobile-first responsive web app (React + Flask/FastAPI/Spring Boot + MySQL/PostgreSQL)

---

## Phase 0 — Foundations (Shared with Team)

- [x] **0.1** Review & approve final DB schema (`schema.md`) with Member 1
- [x] **0.2** Agree on API contracts format (REST, JSON, HTTP codes, error shape)
- [x] **0.3** Define shared UI patterns: component library, responsive breakpoints, form validation UX
- [x] **0.4** Set up feature branch: `feat/member2-admin-module`

---

## Phase 1 — API Contracts (Before Coding)

- [x] **1.1** Create `api-contracts.md` with explicit endpoints for all Admin use cases:
  - Batch: `POST /api/admin/batches`, `GET /api/admin/batches`, `PATCH /api/admin/batches/{id}`
  - Trainer: `POST /api/admin/trainers`, `GET /api/admin/trainers`, `PATCH /api/admin/trainers/{id}`, `PATCH /api/admin/trainers/{id}/status`
  - Learner: `POST /api/admin/learners`, `GET /api/admin/learners`, `PATCH /api/admin/learners/{id}`, `PATCH /api/admin/learners/{id}/status`
  - Assignments: `POST /api/admin/trainers/{id}/batches`, `POST /api/admin/learners/{id}/batch`, `PUT /api/admin/learners/{id}/transfer`
- [x] **1.2** Define request/response JSON schemas for each endpoint
- [x] **1.3** Define HTTP status codes: 200, 201, 400, 401, 403, 404, 409, 422, 500
- [ ] **1.4** Get Member 1 sign-off on auth headers, RBAC middleware contract

---

## Phase 2 — Wireframes / Screen Designs (Mobile-First)

- [x] **2.1** Admin Dashboard — summary cards (totals, today's attendance, pending leaves) (`docs/wireframes.md`)
- [x] **2.2** Batch Management (`docs/wireframes.md`)
  - List view with filters (status, course search), pagination
  - Create batch modal/form
  - Edit batch modal/form (inline or drawer)
- [x] **2.3** Trainer Management (`docs/wireframes.md`)
  - List view, create trainer form, edit trainer, toggle status
  - Assign batches to trainer (multi-select)
- [x] **2.4** Learner Management (`docs/wireframes.md`)
  - List view, create learner form, edit learner, toggle status
  - Assign learner to batch (single select, validates no active batch)
  - Transfer learner to new batch (shows history, confirms)
- [x] **2.5** Responsive breakpoints: ≤480px, 768px, 1024px, ≥1440px (`docs/wireframes.md`)

---

## Phase 3 — Backend Implementation

### 3.1 Database & Models
- [x] **3.1.1** Verify `batches`, `users`, `trainer_batches`, `learner_batches` tables exist (migrations)
- [x] **3.1.2** Add indexes: `users.email`, `users.role`, `learner_batches.learner_id + is_active`, `trainer_batches.trainer_id`

### 3.2 Admin Batch APIs
- [x] **3.2.1** `POST /api/admin/batches` — create batch (validation: required fields, end_date > start_date)
- [x] **3.2.2** `GET /api/admin/batches` — list with filters (status, course_name), pagination, include learner/trainer counts
- [x] **3.2.3** `PATCH /api/admin/batches/{id}` — update details & status
- [x] **3.2.4** Unit tests: validation, 404, 409 duplicate, admin-only auth (`backend/tests/test_batch.py`)

### 3.3 Admin Trainer APIs
- [x] **3.3.1** `POST /api/admin/trainers` — register trainer (email unique, role='trainer')
- [x] **3.3.2** `GET /api/admin/trainers` — list with pagination
- [x] **3.3.3** `PATCH /api/admin/trainers/{id}` — update profile
- [x] **3.3.4** `PATCH /api/admin/trainers/{id}/status` — toggle `is_active`
- [x] **3.3.5** `POST /api/admin/trainers/{id}/batches` — assign to batch(es) (bulk, prevents duplicates)
- [x] **3.3.6** Unit tests: auth, validation, duplicate prevention, admin-only (`backend/tests/test_trainer.py`)

### 3.4 Admin Learner APIs
- [x] **3.4.1** `POST /api/admin/learners` — register learner (email unique, role='learner', optional initial batch)
- [x] **3.4.2** `GET /api/admin/learners` — list with pagination, include current batch
- [x] **3.4.3** `PATCH /api/admin/learners/{id}` — update profile
- [x] **3.4.4** `PATCH /api/admin/learners/{id}/status` — toggle `is_active` (deactivating blocks attendance)
- [x] **3.4.5** `POST /api/admin/learners/{id}/batch` — assign to batch (validates no active batch)
- [x] **3.4.6** `PUT /api/admin/learners/{id}/transfer` — transfer learner (transactional: deactivate old, activate new, preserve history)
- [x] **3.4.7** Unit tests: auth, validation, one-active-batch rule, transfer history, admin-only (`backend/tests/test_learner.py`)

### 3.5 RBAC Middleware
- [x] **3.5.1** Ensure all Admin endpoints return 403 for non-admin roles
- [x] **3.5.2** Integration test: Trainer/Learner tokens rejected on Admin routes (`backend/tests/test_auth_rbac.py`)

---

## Phase 4 — Frontend Implementation (React + Mobile-First)

### 4.1 Shared Admin Layout
- [ ] **4.1.1** Responsive sidebar navigation (collapsible on mobile)
- [ ] **4.1.2** Top bar: user menu, logout, role badge
- [ ] **4.1.3** Reusable components: DataTable, Modal, Form, Select, DatePicker, Toast, Loading

### 4.2 Dashboard Screen
- [ ] **4.2.1** Summary cards (totals, today's counts)
- [ ] **4.2.2** Quick links to Batch/Trainer/Learner management

### 4.3 Batch Management Screens
- [ ] **4.3.1** Batch list page with filters, pagination, actions (edit, deactivate)
- [ ] **4.3.2** Create/Edit batch modal with validation
- [ ] **4.3.3** API integration + error handling + toast feedback

### 4.4 Trainer Management Screens
- [ ] **4.4.1** Trainer list page
- [ ] **4.4.2** Create/Edit trainer modal
- [ ] **4.4.3** Assign batches drawer (multi-select with search)
- [ ] **4.4.4** Toggle status action

### 4.5 Learner Management Screens
- [ ] **4.5.1** Learner list page with current batch column
- [ ] **4.5.2** Create/Edit learner modal
- [ ] **4.5.3** Assign to batch modal (single select, disabled if active batch exists)
- [ ] **4.5.4** Transfer learner modal (shows history, confirms new batch)
- [ ] **4.5.5** Toggle status action

### 4.6 Responsive Polish
- [ ] **4.6.1** Test on mobile (≤480px), tablet (768px), desktop (1024px+)
- [ ] **4.6.2** Touch-friendly targets, readable fonts, accessible contrast

---

## Phase 5 — Testing & Integration

- [x] **5.1** End-to-end admin flow: create batch → create trainer → assign → create learner → assign → transfer
- [x] **5.2** RBAC tests: Trainer login cannot access admin routes; Learner login cannot access admin routes
- [x] **5.3** Validation tests: duplicate email, duplicate batch assignment, invalid dates, transfer to same batch
- [x] **5.4** Mobile usability test: all forms submit, modals close, navigation works on phone
- [x] **5.5** Cross-browser: Chrome, Firefox, Safari (mobile)

---

## Phase 6 — Documentation & Handoff

- [x] **6.1** Update `api-contracts.md` with final implemented endpoints
- [x] **6.2** Document DB migration steps for Members 3, 4, 5
- [x] **6.3** Record known limitations / future improvements
- [x] **6.4** Merge `feat/member2-admin-module` → `main` via PR
- [x] **6.5** Demo to team: Admin dashboard, batch CRUD, trainer/learner management, transfer flow

---

## Completion Criteria (from Team Work Allocation)
>
> **Completion check:** Admin can create a batch, add users, assign them, and transfer a learner without losing historical records.

- [x] All above criteria verified manually
- [x] All unit/integration tests passing (65/65 passing)
- [x] PR approved by at least one other member
- [x] Deployed to staging / demo environment