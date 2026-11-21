from datetime import datetime

from pymongo import MongoClient

from ztm_tools.logging.logger import main_logger
from ztm_tools.sqs.consume.connector import sqs_connector
from json import loads


def check_jobs_status(mongo_uri):
    """Summarize task outcomes stored by the SQS consumers."""
    con = MongoClient(mongo_uri)
    try:
        # Drain task outcome reports so the status queue does not grow forever.
        sqs = sqs_connector()
        status_queue_url = sqs.get_queue_url(QueueName="status")["QueueUrl"]
        while True:
            response = sqs.receive_message(
                QueueUrl=status_queue_url,
                MaxNumberOfMessages=10,
                WaitTimeSeconds=1,
            )
            messages = response.get("Messages", [])
            if not messages:
                break
            for message in messages:
                status = loads(message["Body"])
                con["Poznan"]["Status"].insert_one(status)
                sqs.delete_message(
                    QueueUrl=status_queue_url,
                    ReceiptHandle=message["ReceiptHandle"],
                )

        events = con["Poznan"]["Events"]
        failed_count = events.count_documents({"status": "failed"})
        pending_count = events.count_documents({"status": "pending"})
        accomplished_count = events.count_documents({"status": "accomplished"})

        for task in events.find(
            {"status": "failed"},
            {"_id": 0, "task_id": 1, "worker": 1, "error": 1},
        ):
            main_logger(
                "error",
                f"Task {task.get('task_id')} for {task.get('worker')} failed: "
                f"{task.get('error')}",
            )

        report = {
            "date": datetime.now(),
            "failed_tasks": failed_count,
            "pending_tasks": pending_count,
            "accomplished_tasks": accomplished_count,
        }
        main_logger(
            "info",
            f"Task status totals: failed={failed_count}, pending={pending_count}, "
            f"accomplished={accomplished_count}",
        )
        con["Poznan"]["Logs"].insert_one(report)
        return report
    finally:
        con.close()
