# Paste inside initialize_database() in app/core/database.py after user_cols is fetched:

            if "roll_number" not in user_cols:
                connection.execute("ALTER TABLE users ADD COLUMN roll_number TEXT")
