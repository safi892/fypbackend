# ============================================================
# FILE: fyp_backend/app/core/database.py
#
# FIND (keep this existing lines inside initialize_database()):
#             if "optimization_note" not in existing_cols:
#                 connection.execute(
#                     "ALTER TABLE analysis_history ADD COLUMN optimization_note TEXT"
#                 )
#
# PASTE THE CODE BELOW DIRECTLY BELOW that block (keep 12 spaces indent):
# ============================================================

# Paste inside initialize_database() in app/core/database.py right before connection.commit()

            if "rating" not in existing_cols:
                connection.execute(
                    "ALTER TABLE analysis_history ADD COLUMN rating INTEGER"
                )
