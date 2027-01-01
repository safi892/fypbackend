# ============================================================
# FILE: fyp_backend/app/main.py
#
# 1. FIND (keep this existing import):
# from app.routers.share import router as share_router
#
# PASTE DIRECTLY BELOW IT:
from app.routers.note import router as note_router
#
# 2. FIND (keep this existing line at the bottom of main.py):
# app.include_router(ready_router)
#
# PASTE DIRECTLY BELOW IT:
app.include_router(note_router)
# ============================================================
