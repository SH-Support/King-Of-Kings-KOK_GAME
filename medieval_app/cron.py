"""Short, idempotent jobs triggered by cPanel Cron via the protected Flask endpoint."""
import logging

from .db import connect
from .economy import current_cycle, deliver_pending, settle_cycle
from .game import publish_international
from .warfare import process_due, process_route_milestones

CRON_LOCK_ID = 741202613


def run_due_jobs(bot):
    """Run economy and warfare work once; a PostgreSQL session lock prevents overlap."""
    lock = None
    try:
        lock = connect()
        lock.autocommit = True
        acquired = lock.execute(
            "SELECT pg_try_advisory_lock(%s) AS acquired", (CRON_LOCK_ID,)
        ).fetchone()
        if not acquired or not acquired["acquired"]:
            return {"status": "busy", "settled": 0, "routes": 0, "battles": 0, "reports": 0}

        with connect() as conn:
            cycle = current_cycle()
            settled = settle_cycle(conn, cycle)
            route_events = process_route_milestones(conn)
            battle_results = process_due(conn)

        reports = deliver_pending(bot)

        for event in route_events:
            publish_international(bot, event["message"])

        for result in battle_results:
            publish_international(
                bot, "🏁 <b>گزارش نهایی نبرد</b>\\n" + result["message"]
            )
            for telegram_id in (result["attacker_tg"], result["defender_tg"]):
                try:
                    bot.send_message(
                        telegram_id, result["message"], parse_mode="HTML"
                    )
                except Exception:
                    logging.exception(
                        "Could not privately deliver battle result for campaign %s",
                        result["campaign_id"],
                    )

        return {
            "status": "ok",
            "settled": int(settled or 0),
            "routes": len(route_events),
            "battles": len(battle_results),
            "reports": int(reports or 0),
        }
    finally:
        if lock is not None:
            try:
                lock.execute("SELECT pg_advisory_unlock(%s)", (CRON_LOCK_ID,))
            except Exception:
                pass
            lock.close()
