# ============================================================
# FILE: fyp_backend/app/services/auth_service.py
#
# 1. FIND inside `register_user(payload)`:
#        INSERT INTO users (name, email, password_salt, password_hash, created_at)
#        VALUES (?, ?, ?, ?, ?)
#    REPLACE WITH:
#        INSERT INTO users (name, email, password_salt, password_hash, created_at, roll_number)
#        VALUES (?, ?, ?, ?, ?, ?)
#    And pass (payload.roll_number.strip() if payload.roll_number else None) as the last parameter.
#
# 2. FIND inside `_get_user_from_session(token)`:
#        SELECT s.expires_at, u.id, u.name, u.email
#    Add `, u.roll_number`, then pass `roll_number=session["roll_number"]` to `AuthUser(...)`.
#
# 3. FIND inside `login_user(payload)`:
#        Add `roll_number` to the SELECT query and pass `roll_number=user_row["roll_number"]` to `AuthUser(...)`.
# ============================================================
