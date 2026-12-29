# Paste inside initialize_database() in app/core/database.py right before connection.commit()

            if "rating" not in existing_cols:
                connection.execute(
                    "ALTER TABLE analysis_history ADD COLUMN rating INTEGER"
                )
