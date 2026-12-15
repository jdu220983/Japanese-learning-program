import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.admin import router as admin_router
from app.api.routes.auth import router as auth_router
from app.api.routes.catalog import router as catalog_router
from app.api.routes.kana import router as kana_router
from app.api.routes.flashcards import router as flashcards_router
from app.api.routes.profile import router as profile_router
from app.api.routes.tests import router as tests_router
from app.api.routes.learning import router as learning_router
from app.core.config import api_docs_enabled, cors_origins, is_production
from app.core.limits import BodySizeLimitMiddleware
from app.core.sessions import CSRF_HEADER, CSRF_VALUE
from app.db import init_db

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()  # schema and seed data once at startup, not on every request
    yield


docs_enabled = api_docs_enabled()
app = FastAPI(
    title="Japanese Language Learning API",
    version="0.2.0",
    description="API for learning Japanese vocabulary, grammar, kanji and progress tracking.",
    lifespan=lifespan,
    docs_url="/docs" if docs_enabled else None,
    redoc_url="/redoc" if docs_enabled else None,
    openapi_url="/openapi.json" if docs_enabled else None,
)

# Only known frontend origins. Credentials are not needed: the admin token is
# sent in the Authorization header, not in cookies.
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "X-Requested-With"],
)


UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


@app.middleware("http")
async def csrf_guard(request: Request, call_next):
    # Learner requests are authenticated by a cookie, so every state-changing call
    # must prove it came from our own JavaScript: browsers do not let other sites
    # add custom headers to cross-site requests without a CORS preflight, which
    # our CORS policy rejects. Admin endpoints use a Bearer token instead.
    path = request.url.path
    if (request.method in UNSAFE_METHODS and path.startswith("/api/v1/") and not path.startswith("/api/v1/admin")
            and request.headers.get(CSRF_HEADER) != CSRF_VALUE):
        return JSONResponse({"detail": {"code": "csrf", "message": "Missing X-Requested-With header"}}, status_code=403)
    return await call_next(request)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=()")
    if request.url.path.startswith("/api/"):
        # API answers are data, never pages: nothing in them may run or be framed.
        # Image endpoints set their own (stricter, sandboxed) policy, which setdefault keeps.
        response.headers.setdefault("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
    if is_production():
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    if request.url.path.startswith("/api/v1/admin"):
        response.headers.setdefault("Cache-Control", "no-store")
    return response


# Outermost: oversized bodies are refused before any other code touches them.
app.add_middleware(BodySizeLimitMiddleware)

app.include_router(learning_router)
app.include_router(admin_router)
app.include_router(auth_router)
app.include_router(profile_router)
app.include_router(tests_router)
app.include_router(flashcards_router)
app.include_router(catalog_router)
app.include_router(kana_router)


@app.get("/health")
def health_check():
    return {"status": "ok", "service": "japanese-learning-api"}


@app.get("/api/v1/dashboard")
def get_dashboard():
    # Demo data: not used by the current frontend. Kept for API compatibility.
    return {
        "user": "demo_user",
        "daily_goal": 20,
        "completed_today": 12,
        "streak": 8,
        "next_lesson": "JLPT N5: Hiragana review",
    }
