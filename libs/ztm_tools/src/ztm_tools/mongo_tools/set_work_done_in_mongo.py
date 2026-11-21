from ztm_tools.mongo_tools.mongo_connect import create_mongo_connection
from ztm_tools.logging.logger import main_logger
from os import getenv

def set_work_done_in_mongo(task_id, work_status, error=None):
    """
    Set work as done in MongoDB collection "Events" as done
    :param task_id: accomplished message
    :param work_status: work status
    :param error: error message
    :return: None
    """
    con = create_mongo_connection(getenv("MONGO_URI"))
    if con is None:
        raise ConnectionError("Cannot connect to MongoDB to record task status")
    try:
        collection = con["Poznan"]["Events"]
        fields = {"status": work_status, "error": str(error) if error is not None else None}
        result = collection.update_one({"task_id": task_id}, {"$set": fields})
        if result.matched_count == 0:
            raise LookupError(f"Task {task_id} was not found in MongoDB Events")
    finally:
        con.close()


def get_task_status(task_id):
    """Return the persisted status for a task, or None if it is unknown."""
    con = create_mongo_connection(getenv("MONGO_URI"))
    if con is None:
        raise ConnectionError("Cannot connect to MongoDB to read task status")
    try:
        task = con["Poznan"]["Events"].find_one(
            {"task_id": task_id},
            {"_id": 0, "status": 1},
        )
        return task.get("status") if task else None
    finally:
        con.close()
