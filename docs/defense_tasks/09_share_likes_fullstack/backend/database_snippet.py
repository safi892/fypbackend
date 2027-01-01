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
                CREATE TABLE IF NOT EXISTS share_likes (
                    share_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (share_id, user_id),
                    FOREIGN KEY (share_id) REFERENCES code_shares (id) ON DELETE CASCADE,
                    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
                )
                """
            )
