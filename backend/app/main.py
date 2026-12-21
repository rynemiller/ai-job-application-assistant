from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import models  # noqa: F401 (registers the tables)
from app.database import create_db_and_tables
from app.routes import health, resumes, jobs


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield


app = FastAPI(title="AI Job Application Assistant", version="0.1.0", lifespan=lifespan)
app.include_router(health.router)
app.include_router(resumes.router)
app.include_router(jobs.router)