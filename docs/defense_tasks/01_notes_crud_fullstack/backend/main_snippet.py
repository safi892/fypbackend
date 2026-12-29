# Add these two lines to fyp_backend/app/main.py

# 1. With the other router imports at the top:
from app.routers.note import router as note_router

# 2. With the other app.include_router(...) calls at the bottom:
app.include_router(note_router)
