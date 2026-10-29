from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.web.auth import router as auth_router
from app.web.documents import router as documents_router
from app.web.routes import router

settings = get_settings()

app = FastAPI(title="Chunkwise API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
app.include_router(router)
app.include_router(auth_router)
app.include_router(documents_router)
