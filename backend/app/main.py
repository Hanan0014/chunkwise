from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import ingest
from app.config import get_settings
from app.db.session import new_session
from app.web.auth import router as auth_router
from app.web.documents import router as documents_router
from app.web.quizzes import router as quizzes_router
from app.web.routes import router

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    with new_session() as session:
        ingest.fail_interrupted_jobs(session)  # jobs cut off by a restart must not look stuck
    yield


app = FastAPI(title="Chunkwise API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
app.include_router(router)
app.include_router(auth_router)
app.include_router(documents_router)
app.include_router(quizzes_router)
