import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from redis.asyncio import Redis

from app.config import get_settings
from app.db import dispose_engine, init_engine
from app.routers import auth, health
from app.telemetry import setup_telemetry


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    logging.basicConfig(level=settings.log_level)
    init_engine()
    app.state.redis = Redis.from_url(settings.redis_url, decode_responses=True)
    yield
    await app.state.redis.aclose()
    await dispose_engine()


app = FastAPI(title="pilon-auth-service", lifespan=lifespan)
app.include_router(health.router)
app.include_router(auth.router)

setup_telemetry(app)
