# ============================================================
# FILE: fyp_backend/app/core/database.py
#
# FIND (keep this existing line inside initialize_database()):
#             connection.commit()
#
# PASTE THE CODE BELOW DIRECTLY ABOVE `connection.commit()` (keep 12 spaces indent):
# ============================================================

# Paste inside initialize_database() in app/core/database.py right before connection.commit()

           connection.execute(
                """
                CREATE TABLE IF NOT EXISTS user_notes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    share_id INTEGER,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
                )
                """
            )
            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_user_notes_user
                ON user_notes (user_id, created_at)
                """
            )
