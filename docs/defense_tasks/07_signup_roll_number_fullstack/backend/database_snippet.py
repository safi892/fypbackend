# ============================================================
# FILE: fyp_backend/app/core/database.py
#
# FIND (keep this existing line inside initialize_database()):
#             if "optimize_count" not in user_cols:
#                 connection.execute("ALTER TABLE users ADD COLUMN optimize_count INTEGER NOT NULL DEFAULT 0")
#
# PASTE THE CODE BELOW DIRECTLY BELOW that line (keep 12 spaces indent):
# ============================================================

# Paste inside initialize_database() in app/core/database.py after user_cols is fetched:

            if "roll_number" not in user_cols:
                connection.execute("ALTER TABLE users ADD COLUMN roll_number TEXT")
