from ztm_tools.mongo_tools.mongo_connect import create_mongo_connection
from ztm_tools.logging.logger import main_logger
from os import getenv

def check_no_active():
    """
    Check, it there is no information with 'active' status in MongoDB collection Stop_times_arch
    :return: None - creates enrtry in MongoDb with 'active' status
    """
    con = create_mongo_connection(getenv("MONGO_URI"))
    col = con["Poznan"]["Stop_times_arch"]
    last_entry = col.find().sort("created_at", -1).limit(1)
    if last_entry:
        if last_entry.get("status"):
            col.update_one({"_id": last_entry["_id"]}, {"$set": {"status": "active"}})
        else:
            emergency_entry = col.find().limit(1)
            if emergency_entry:
                col.update_one({"_id": emergency_entry["_id"]}, {"$set": {"status": "active"}})
            else:
                main_logger("error", "MongoDB collection 'Stop_times_arch' has no entry with status")
    else:
        main_logger("error", "Cannot check MongoDB if has 'active' status!")
    col.close()
