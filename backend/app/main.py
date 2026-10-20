from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.web.routes import router
from app.web.spike import router as spike_router  # T05 spike only

settings = get_settings()

app = FastAPI(title="Chunkwise API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_methods=["GET"],
    allow_headers=["*"],
)
app.include_router(router)
app.include_router(spike_router)  # T05 spike only
