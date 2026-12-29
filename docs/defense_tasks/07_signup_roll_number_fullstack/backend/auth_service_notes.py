# Changes inside fyp_backend/app/services/auth_service.py:
#
# 1. In register_user(...):
#    Change INSERT query to include roll_number:
#      INSERT INTO users (name, email, password_salt, password_hash, created_at, roll_number)
#      VALUES (?, ?, ?, ?, ?, ?)
#    Pass (payload.roll_number.strip() if payload.roll_number else None) as the last parameter.
#
# 2. In every SELECT from users that constructs AuthUser(...):
#    Include roll_number in SELECT list and pass:
#      roll_number=row["roll_number"]
