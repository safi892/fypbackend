# Paste inside initialize_database() in app/core/database.py right before connection.commit()

            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS share_comments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    share_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    body TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (share_id) REFERENCES code_shares (id) ON DELETE CASCADE,
                    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
                )
                """
            )
            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_share_comments_share
                ON share_comments (share_id, id ASC)
                """
            )
