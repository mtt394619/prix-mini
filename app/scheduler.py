import asyncio
import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from . import config, db, search

logger = logging.getLogger("prix-mini.scheduler")
scheduler = AsyncIOScheduler()


async def check_all_items() -> None:
    items = db.list_items()
    logger.info("Vérification planifiée de %d objet(s)", len(items))
    for item in items:
        try:
            offers = await search.search_offers(item["name"])
        except Exception:
            logger.exception("Échec de la vérification de %r", item["name"])
            continue
        best_new = offers["new"][0]["price"] if offers["new"] else None
        best_used = offers["used"][0]["price"] if offers["used"] else None
        alerts = db.record_check(item["id"], best_new, best_used)
        for condition, old_price, new_price in alerts:
            logger.info(
                "Alerte %s sur %r : %.2f € -> %.2f €",
                condition,
                item["name"],
                old_price,
                new_price,
            )


def start_scheduler() -> None:
    scheduler.add_job(
        check_all_items,
        "interval",
        hours=config.CHECK_INTERVAL_HOURS,
        id="check_items",
        max_instances=1,
    )
    scheduler.start()


def stop_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
