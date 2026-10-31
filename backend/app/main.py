import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import ingest, limits
from app.config import get_settings
from app.db.session import new_session
from app.web.auth import router as auth_router
from app.web.documents import router as documents_router
from app.web.quizzes import router as quizzes_router
from app.web.routes import router
from app.web.summaries import router as summaries_router

settings = get_settings()
logger = logging.getLogger(__name__)
PURGE_EVERY_SECONDS = 3600


def _purge() -> None:
    with new_session() as session:
        limits.purge_expired(session)


async def _purge_while_awake() -> None:
    # Render free has no cron and sleeps when idle, so the API purges at start and hourly.
    while True:
        await asyncio.sleep(PURGE_EVERY_SECONDS)
        try:
            await asyncio.to_thread(_purge)
        except Exception:  # a database blip must not stop later purges
            logger.exception("Hourly purge failed")


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    with new_session() as session:
        ingest.fail_interrupted_jobs(session)  # jobs cut off by a restart must not look stuck
    _purge()
    purging = asyncio.create_task(_purge_while_awake())
    yield
    purging.cancel()


app = FastAPI(title="Chunkwise API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)
app.include_router(router)
app.include_router(auth_router)
app.include_router(documents_router)
app.include_router(quizzes_router)
app.include_router(summaries_router)
