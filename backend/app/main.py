from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.learning import router as learning_router
from app.api.routes.admin import router as admin_router

app = FastAPI(
    title="Japanese Language Learning API",
    version="0.1.0",
    description="API for learning Japanese vocabulary, grammar, kanji and progress tracking.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(learning_router)
app.include_router(admin_router)


@app.get("/health")
def health_check():
    return {"status": "ok", "service": "japanese-learning-api"}


@app.get("/api/v1/dashboard")
def get_dashboard():
    return {
        "user": "demo_user",
        "daily_goal": 20,
        "completed_today": 12,
        "streak": 8,
        "next_lesson": "JLPT N5: Hiragana review",
    }
