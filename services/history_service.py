import asyncio
from datetime import datetime, timedelta, timezone
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import History
from config import HISTORY_WORKER_COOLDOWN, HISTORY_LIVE_LIMIT


def delete_old_history(db: Session, days: int = HISTORY_LIVE_LIMIT) -> int:
    cutoff_date = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=days)
    result = db.execute(
        delete(History).where(History.date < cutoff_date)
    )
    db.commit()
    return result.rowcount


async def history_background_worker():
    while True:
        try:
            def _run_cleanup():
                with SessionLocal() as db:
                    deleted_count = delete_old_history(db, days=HISTORY_LIVE_LIMIT)
                    if deleted_count:
                        print(f"[History Worker]: Удалено {deleted_count} устаревших записей")

            await asyncio.to_thread(_run_cleanup)
        except asyncio.CancelledError:
            break
        except Exception as e:
            print(f"[History Worker Error]: {e}")

        await asyncio.sleep(HISTORY_WORKER_COOLDOWN * 3600)
