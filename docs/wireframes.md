# Admin Module — Mobile-First Wireframes & Screen Designs

**Owner:** Member 2  
**Scope:** Admin Dashboard, Batch Management, Trainer Management, Learner Management  
**Breakpoints:** Mobile (`<=480px`), Tablet (`768px`), Laptop (`1024px`), Desktop (`>=1440px`)

---

## 1. Responsive Layout & Breakpoints (2.5)

| Breakpoint | Sidebar | Top Bar | Tables / Lists | Modals / Drawers |
|---|---|---|---|---|
| `<= 480px` (Mobile) | Hidden by default; slide-over drawer via hamburger button | Hamburger + Page title + Role badge + Logout icon | Card-stacked rows or horizontal scroll with sticky first column; 44px min touch targets | Full-width bottom sheet / full-screen modal |
| `768px` (Tablet) | Collapsible drawer (240px) | Hamburger + Title + User menu | Compact table with 4–5 key columns | Centered modal (max-width 520px) |
| `1024px` (Laptop) | Persistent 240px left sidebar | Title + User email + `ADMIN` badge + Logout | Full table with inline actions | Centered modal (560px) / right drawer (420px) |
| `>= 1440px` (Desktop) | Persistent 260px left sidebar | Same + max-width 1280px content container | Full table + generous cell padding | Centered modal (600px) / right drawer (460px) |

### Shared Shell (`AdminLayout`)
```text
+------------------------------------------------------------------+
| [=] Calibo Admin                    [admin@calibo.ai] [ADMIN] [->|]
+----------------+-------------------------------------------------+
| Dashboard      |  Page Header + Primary CTA (+ Create ...)       |
| Batches        |                                                 |
| Trainers       |  Filters / Search Bar                           |
| Learners       |                                                 |
|                |  Main Content (Cards / DataTable / Pagination)  |
+----------------+-------------------------------------------------+
```

---

## 2. Admin Dashboard (2.1)

```text
+------------------------------------------------------------------+
| Admin Dashboard                                                  |
+------------------------------------------------------------------+
| [ Total Batches: 8 ]  [ Active Trainers: 12 ]  [ Learners: 145 ] |
| [ Active Batches: 5 ] [ Inactive Users: 3 ]                      |
+------------------------------------------------------------------+
| Quick Actions                                                    |
| [ + New Batch ]   [ + Register Trainer ]   [ + Register Learner ]|
+------------------------------------------------------------------+
| Recent Batches (Top 5)                                           |
| Name          | Course        | Dates              | Status      |
| AI-2026-A     | GenAI B.Tech  | 2026-01-10..06-30  | [active]    |
+------------------------------------------------------------------+
```
- **Mobile (`<=480px`):** Summary cards stack 1 per row (or 2-col grid for compact KPIs); Quick Action buttons stack full-width.

---

## 3. Batch Management (2.2)

### List View
- **Filters:** Status dropdown (`All`, `active`, `completed`, `inactive`) + Course search input.
- **Columns:** Batch Name, Course, Start Date, End Date, Status badge, Counts (`Trainers / Learners`), Actions (`Edit`).
- **Pagination:** `Prev | Page X of Y | Next` (20 items/page default).

### Create / Edit Batch Modal
- Fields:
  - `Batch Name` (text, required, 1–100 chars)
  - `Course Name` (text, required, 1–100 chars)
  - `Start Date` (date picker, required)
  - `End Date` (date picker, required, client + server check `end_date > start_date`)
  - `Status` (edit mode only: `active`, `completed`, `inactive`)
- Footer: `Cancel` + `Save Batch` (disabled while submitting).

---

## 4. Trainer Management (2.3)

### List View
- **Columns:** Full Name, Email, Mobile, Status (`Active`/`Inactive` toggle), Assigned Batches (pills), Actions (`Edit`, `Assign Batches`).
- **Actions:**
  - `+ Register Trainer` -> Create Trainer Modal (`full_name`, `email`, `password` min 8 chars, `mobile`).
  - `Edit` -> Edit Trainer Modal (`full_name`, `mobile`, `is_active`).
  - `Toggle Status` -> Immediate `PATCH /api/admin/trainers/{id}/status` with toast confirmation.
  - `Assign Batches` -> Right-hand Drawer (`4.4.3`) with searchable multi-select checklist of active batches (`POST /api/admin/trainers/{id}/batches`).

---

## 5. Learner Management (2.4)

### List View
- **Columns:** Full Name, Email, Mobile, Current Batch (or `Unassigned`), Status (`Active`/`Inactive`), Actions (`Edit`, `Assign` / `Transfer`).
- **Actions:**
  - `+ Register Learner` -> Create Learner Modal (`full_name`, `email`, `password`, `mobile`, optional initial `batch_id`).
  - `Edit` -> Edit Learner Modal (`full_name`, `mobile`, `is_active`).
  - `Assign Batch` (enabled only when `current_batch === null`) -> Single-select active batch modal (`POST /api/admin/learners/{id}/batch`).
  - `Transfer Batch` (enabled when `current_batch !== null`) -> Modal showing:
    1. Current active batch banner
    2. Historical batch assignments table (`batch_name`, `assignment_date`, `Active`/`Past` badge)
    3. Target `New Batch` dropdown (excludes current batch)
    4. Confirmation button (`Confirm Transfer` -> `PUT /api/admin/learners/{id}/transfer`).
  - `Toggle Status` -> `PATCH /api/admin/learners/{id}/status` (warns that deactivating blocks attendance).
