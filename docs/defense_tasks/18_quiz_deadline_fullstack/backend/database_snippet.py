# ============================================================
# FILE: fyp_backend/app/core/database.py
#
# FIND (keep this existing line inside initialize_database()):
#             connection.commit()
#
# PASTE THE CODE BELOW DIRECTLY ABOVE `connection.commit()` (keep 12 spaces indent):
# ============================================================

# Paste inside initialize_database() in app/core/database.py right before connection.commit()

            quiz_cols = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(quizzes)").fetchall()
            }
            if "due_date" not in quiz_cols:
                connection.execute("ALTER TABLE quizzes ADD COLUMN due_date TEXT")
