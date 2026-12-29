# Task 07: Add a New Field to User Signup (`roll_number`)

**Supervisor might say:**
- "Add Student Roll Number (or Phone Number / Role) to Registration and store it in the `users` table."

## Files in this folder
| File | Copy to | Action |
|---|---|---|
| `backend/database_snippet.py` | `fyp_backend/app/core/database.py` | Paste inside `initialize_database()` |
| `backend/auth_schema.py` | `fyp_backend/app/schemas/auth.py` | Replace entire file |
| `backend/auth_service_notes.py` | `fyp_backend/app/services/auth_service.py` | Update INSERT & AuthUser return |
| `android/AuthModels.kt` | `codeReviewer/.../data/api/AuthModels.kt` | Replace entire file |
| `android/SignupField_snippet.kt` | `codeReviewer/.../ui/screens/welcome/SignupScreen.kt` | Add field & pass to register() |
