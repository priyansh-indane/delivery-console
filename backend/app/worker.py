import asyncio
import logging

from app.config import settings
from app.db import SessionLocal
from app.services.movement import auto_cancel, move_riders, retry_unassigned

log = logging.getLogger("worker")


def _run(step) -> None:
    # a separate session per step, so one failing step cannot block the others
    try:
        with SessionLocal() as db:
            step(db)
    except Exception:
        log.exception("worker step %s failed", step.__name__)


def run_tick() -> None:
    _run(auto_cancel)
    _run(retry_unassigned)
    _run(move_riders)


async def worker_loop() -> None:
    log.info("worker started")
    while True:
        await asyncio.to_thread(run_tick)  # DB work runs off the event loop
        await asyncio.sleep(settings.tick_seconds)