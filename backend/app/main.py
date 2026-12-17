import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.db import Base, engine
import app.models  # noqa: F401  (registers tables)
from app.routers import auth, orders, riders, stores
from app.worker import worker_loop


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    task = asyncio.create_task(worker_loop()) if settings.run_worker else None
    yield
    if task:
        task.cancel()


app = FastAPI(title="Delivery Management Console", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(stores.router)
app.include_router(orders.router)
app.include_router(riders.router)


@app.get("/health")
def health():
    return {"status": "ok"}