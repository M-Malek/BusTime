from datetime import datetime, timedelta
from ztm_tools.mongo_tools.mongo_connect import create_mongo_connection
from os import getenv

from src.log_logging import main_logger

def garbage_collector():
    con = create_mongo_connection(getenv("MONGO_URI"))
    if con is None:
        main_logger("error", "Garbage collection skipped: MongoDB connection failed")
        return 0

    col = con["Poznan"]["Vehicles"]
    cutoff = datetime.now() - timedelta(hours=12)
    result = col.delete_many({"timestamp": {"$lt": cutoff}})
    main_logger("info", f"Garbage collection removed {result.deleted_count} vehicle entries older than 12 hours")
    con.close()
    return result.deleted_count
