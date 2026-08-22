# Implementation Plan — Smart Hostel & Mess Management System (HostelIQ)

An enterprise-grade, paperless, role-separated Smart Hostel & Mess Management System designed for college hostels. The system eliminates paper slips, manual registers, duplicate mess tokens, and attendance roll calls by introducing intelligent fallback outpass routing, digital parent consent, camera-enabled QR gate scanning, exception-based room attendance, and fraud-resistant meal tokens.

---

## 1. System Architecture & High-Level Design

```
+---------------------------------------------------------------------------------------------------+
|                                       PRESENTATION LAYER                                          |
|  +-------------+  +-------------+  +-------------+  +-------------+  +-------------+  +--------+  |
|  |   STUDENT   |  |   PARENT    |  |     RC      |  |   WARDEN    |  | GATEKEEPER  |  |  MESS  |  |
|  |   PORTAL    |  |   PORTAL    |  |   PORTAL    |  |   PORTAL    |  |   PORTAL    |  | STAFF  |  |
|  +-------------+  +-------------+  +-------------+  +-------------+  +-------------+  +--------+  |
|         |                |                |                |                |              |      |
|         +----------------+----------------+----------------+----------------+--------------+      |
|                                                   | (HTTPS REST / JSON / Signed QR Tokens)         |
+---------------------------------------------------|-----------------------------------------------+
                                                    v
+---------------------------------------------------------------------------------------------------+
|                                       FASTAPI BACKEND CORE                                        |
|  +---------------------+  +----------------------+  +---------------------+  +-----------------+  |
|  | Authentication API  |  | Outpass Router &     |  | Gate Verification   |  | Exception       |  |
|  | & RBAC Enforcement  |  | Fallback Engine      |  | & Anti-Replay Engine|  | Attendance Core |  |
|  +---------------------+  +----------------------+  +---------------------+  +-----------------+  |
|  +---------------------+  +----------------------+  +---------------------+  +-----------------+  |
|  | Mess Token Atomic   |  | Parent Consent &     |  | Complaints, Fees &  |  | Immutable       |  |
|  | Concurrency Engine  |  | Alert Rule Engine    |  | Admin Management    |  | Audit Trail     |  |
|  +---------------------+  +----------------------+  +---------------------+  +-----------------+  |
+---------------------------------------------------|-----------------------------------------------+
                                                    v
+---------------------------------------------------------------------------------------------------+
|                                          DATA PERSISTENCE                                         |
|  +---------------------------------------------------------------------------------------------+  |
|  | Relational Database (SQLAlchemy ORM — SQLite Zero-Config Local / Oracle DB / PostgreSQL)   |  |
|  | Tables: users, students, parents, hostels, blocks, rooms, rc_assignments, outpasses,        |  |
|  | gate_events, meals, mess_tokens, complaints, fees, notifications, audit_logs               |  |
|  +---------------------------------------------------------------------------------------------+  |
+---------------------------------------------------------------------------------------------------+
```

---

## 2. Key Modules & Business Rule Engines

### A. Intelligent Outpass Routing & Lifecycle State Machine
```
[DRAFT] 
   │ Submit
   ▼
[PENDING_PARENT] ──Parent Rejects──► [REJECTED]
   │ Parent Approves
   ▼
[PENDING_RC] ──── Check Assigned RC Status ────► If Unavailable: Route to Backup RC ──► If Unavailable: Escalate to Warden
   │ RC Approves / Rejects
   ├─► [REJECTED]
   ▼
[APPROVED] (Generates HMAC-SHA256 Signed QR Pass)
   │ Student Scans at Gate
   ▼
[ACTIVE (EXITED)] ──── Return Deadline Passes ────► [OVERDUE] (Instant Alerts to RC & Parent)
   │ Student Scans Return at Gate                        │ Student Scans Return
   └──────────────────────────┬──────────────────────────┘
                              ▼
                          [RETURNED] ──► [CLOSED]
```

### B. Anti-Fraud Concurrency-Safe Mess Token Engine
- **Token Request Lifecycle**: `MENU` ➔ `ELIGIBILITY_CHECK` (Hostel active, assigned mess, not exited/outside, account valid) ➔ `ATOMIC_CAPACITY_RESERVATION` ➔ `TOKEN_ISSUED` (Signed QR) ➔ `GATE/MESS_SCAN` ➔ `REDEEMED`.
- **Database Constraint**: `UNIQUE(student_id, meal_id, meal_date)` ensures zero duplicate generation per student.
- **Race Condition Protection**: Atomic `UPDATE meal_schedules SET remaining_capacity = remaining_capacity - 1 WHERE id = :id AND remaining_capacity > 0` prevents over-allocation when remaining quota is 1.

### C. Exception-Based Night Attendance Engine
- RCs do not spend hours manually ticking 100+ names.
- The system automatically classifies residents into:
  1. **PRESENT**: Inside hostel (no active outpass or returned through gate).
  2. **OUTSIDE (AUTHORIZED)**: Valid active outpass with expected return time in the future.
  3. **OVERDUE**: Active outpass whose expected return time has elapsed.
  4. **UNACCOUNTED / ANOMALY**: Missing gate event, conflict, or unapproved absence.
- RC Dashboard highlights only the **Actionable Exceptions** (e.g. 3 students requiring verification instead of 100).

### D. Multi-Role RBAC System
- **STUDENT**: Request outpass, view personal QR gate pass, request mess token, file complaints, view fees, notification center.
- **PARENT**: View linked child's status, one-click outpass approval/rejection, real-time gate exit/return alerts.
- **RC (Residential Caretaker)**: Room presence exception dashboard, outpass approvals (assigned + fallback forwarded), set on-duty/unavailable status, complaint resolution.
- **WARDEN**: Hostel-wide analytics, escalated outpass approvals, RC duty schedules, gate anomaly oversight.
- **GATEKEEPER**: High-speed camera/token scanner, instant photo verification, server-side timestamped exit and return validation.
- **MESS STAFF**: High-speed meal token scanner, real-time capacity and redemption metrics, duplicate scan rejection.
- **ADMIN**: Manage hostels, blocks, rooms, allocations, meal schedules, fee structures, system settings, and full immutable audit log.

---

## 3. Database Schema (Entities & Constraints)

1. **`users`**: `id`, `email`, `hashed_password`, `full_name`, `role`, `phone`, `is_active`, `created_at`
2. **`students`**: `id`, `user_id`, `reg_number`, `hostel_id`, `block_id`, `room_no`, `parent_id`, `assigned_rc_id`, `photo_url`, `is_outside`
3. **`parents`**: `id`, `user_id`, `emergency_contact`, `relationship`
4. **`rc_profiles`**: `id`, `user_id`, `hostel_id`, `block_id`, `is_available`, `backup_rc_id`, `workload_count`
5. **`hostels` & `blocks` & `rooms`**: Hierarchical hostel structure.
6. **`outpasses`**: `id`, `outpass_code`, `student_id`, `destination`, `reason`, `start_time`, `expected_return_time`, `actual_exit_time`, `actual_return_time`, `status`, `parent_consent_status`, `assigned_rc_id`, `approved_by_rc_id`, `is_fallback_routed`, `qr_token`, `created_at`
7. **`parent_consents`**: `id`, `outpass_id`, `parent_id`, `status`, `action_timestamp`, `remarks`
8. **`gate_events`**: `id`, `outpass_id`, `student_id`, `event_type` (`EXIT`/`RETURN`), `gate_id`, `timestamp`, `verification_method`, `scanned_by_user_id`
9. **`meals` & `meal_schedules`**: `id`, `meal_name`, `category` (Non-Veg/Special), `meal_date`, `meal_type` (Lunch/Dinner), `total_capacity`, `remaining_capacity`, `cutoff_time`
10. **`mess_tokens`**: `id`, `token_code`, `student_id`, `schedule_id`, `status` (`ISSUED`/`REDEEMED`/`CANCELLED`), `qr_token`, `issued_at`, `redeemed_at`
11. **`complaints`**: `id`, `student_id`, `category`, `title`, `description`, `location`, `priority`, `status`, `assigned_to_user_id`, `created_at`, `resolved_at`
12. **`fees`**: `id`, `student_id`, `fee_type`, `amount`, `due_date`, `status`, `paid_at`, `payment_ref`
13. **`notifications`**: `id`, `user_id`, `title`, `message`, `category`, `is_read`, `created_at`
14. **`audit_logs`**: `id`, `user_id`, `action`, `entity_name`, `entity_id`, `old_state`, `new_state`, `ip_address`, `timestamp`

---

## 4. Proposed File Structure

```
c:/VISHNU/SEM III/sih/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                # FastAPI entry point & routers mounting
│   │   ├── config.py              # App settings & JWT secrets
│   │   ├── database.py            # SQLAlchemy engine, session, Base
│   │   ├── models.py              # Complete relational ORM models
│   │   ├── schemas.py             # Pydantic request/response schemas
│   │   ├── security.py            # Password hashing, JWT utils, QR HMAC signing
│   │   ├── seed_data.py           # Rich demo seed data generator
│   │   ├── routers/
│   │   │   ├── auth.py            # Login, registration, profile, quick-demo switch
│   │   │   ├── outpass.py         # Outpass lifecycle & intelligent routing
│   │   │   ├── parent.py          # Parent consent & notification endpoints
│   │   │   ├── gate.py            # Gatekeeper high-speed QR exit/return verification
│   │   │   ├── attendance.py      # Exception-based room attendance analytics
│   │   │   ├── mess.py            # Concurrency-safe mess token requests & redemptions
│   │   │   ├── complaints.py      # Complaint filing, tracking & resolution
│   │   │   ├── fees.py            # Fee tracking & reminder generation
│   │   │   ├── admin.py           # Admin configuration & system audit logs
│   │   │   └── notifications.py   # Real-time in-app notification center
│   │   └── services/
│   │       ├── outpass_service.py # Routing logic, backup fallback & escalation
│   │       ├── mess_service.py    # Concurrency safe token issuer & validator
│   │       ├── attendance_service.py # Exception detection algorithm
│   │       └── audit_service.py   # Immutable audit log recorder
│   └── requirements.txt
├── frontend/
│   ├── index.html                 # Single page application entry with modern styling
│   ├── css/
│   │   ├── main.css               # Design system, CSS variables, dark/light themes, glassmorphism
│   │   └── components.css         # UI cards, modals, tables, badges, scanner frames
│   └── js/
│       ├── app.js                 # App routing, global state, demo role quick-switcher
│       ├── api.js                 # Clean REST API client with JWT interceptors
│       ├── views/
│       │   ├── studentView.js     # Student Dashboard, Outpass Request, Digital QR Pass, Mess Tokens
│       │   ├── parentView.js      # Parent Consent Portal & Student Movement Tracker
│       │   ├── rcView.js          # RC Exception Attendance, Pending Outpasses, Availability Toggle
│       │   ├── wardenView.js      # Warden Analytics, Escalated Passes, Overall Occupancy
│       │   ├── gatekeeperView.js  # High-speed QR Camera & Manual Entry/Exit Scanner
│       │   ├── messStaffView.js   # Real-time Mess Token Redemption Scanner & Meal Stats
│       │   └── adminView.js       # Admin Configuration, User Management & Audit Log Explorer
│       └── utils/
│           ├── qrHelper.js        # QR Code rendering and camera stream reader
│           └── ui.js              # Modals, toasts, confirm dialogs, loaders
├── run.py                         # Single-command launcher (seeds DB & boots FastAPI server)
└── README.md                      # Comprehensive documentation & Hackathon Demo Guide
```

---

## 5. Verification Plan

### Automated / Programmatic Tests
1. Backend test script (`test_system.py`) to verify:
   - User authentication and role access rejection on unauthorized endpoints.
   - Outpass creation -> Parent Consent -> RC Availability Fallback -> QR pass generation.
   - Gate exit and return scan validation with timestamp and state transitions.
   - Mess token concurrent request protection (unique constraint + quota exhaustion).
   - Night attendance calculation verifying correct exception identification.

### Interactive Hackathon Demonstration Scenarios
1. **Scenario 1: End-to-End Outpass Flow with RC Fallback**
   - Log in as Student -> Request outpass for weekend visit.
   - Log in as Parent -> Review details & approve.
   - System recognizes assigned RC is *Unavailable* -> Auto-routes to Backup RC.
   - Log in as Backup RC -> View routed pass & approve.
   - Switch to Student -> Instant Digital QR Pass generated with HMAC signature.
   - Switch to Gatekeeper -> Scan QR code -> Validated exit recorded.
   - Switch to Gatekeeper -> Scan QR code for return -> Return recorded, pass closed.
2. **Scenario 2: Overdue Return & Anomaly Detection**
   - Trigger overdue condition -> Alert sent to RC & Parent -> Status badge turns red `OVERDUE`.
3. **Scenario 3: Non-Veg Mess Token with Anti-Duplicate & Anti-Race Protection**
   - Student requests Friday Chicken Lunch token -> Issued successfully.
   - Student attempts second request -> Rejected with 409 Conflict duplicate error.
   - Mess Staff scans token -> Redeemed successfully. Second scan rejected as "Already Redeemed".
4. **Scenario 4: Exception-Based Night Attendance**
   - RC opens Night Attendance -> Out of 50 students, instantly displays `47 Accounted / 3 Action Required` with clear breakdown.
