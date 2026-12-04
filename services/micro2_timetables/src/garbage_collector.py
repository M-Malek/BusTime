from datetime import datetime, timedelta
from os import getenv

from ztm_tools.logging.logger import main_logger
from ztm_tools.mongo_tools.mongo_connect import create_mongo_connection


def garbage_collector():
    con = create_mongo_connection(getenv("MONGO_URI"))
    if con is None:
        main_logger("error", "Garbage collection skipped: MongoDB connection failed")
        return 0

    try:
        col = con["Poznan"]["Line_info"]
        cutoff = datetime.now() - timedelta(days=2)
        result = col.delete_many({
            "last_processed_timestamp": {"$lt": cutoff},
            "status": {"$ne": "COMPLETED"},
        })
        main_logger(
            "info",
            f"Garbage collection removed {result.deleted_count} Line_info entries older than 2 days and not completed",
        )
        return result.deleted_count
    finally:
        con.close()
