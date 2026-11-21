"""Report failed task messages found in SQS or MongoDB."""

import json
import os

from pymongo import MongoClient

from ztm_tools.logging.logger import main_logger
from ztm_tools.sqs.consume.connector import sqs_connector


def error_message_handler(mongo_uri=None):
    """Log each failed message in the SQS status queue and MongoDB.

    The SQS message is left in the queue; its visibility is restored after it
    is inspected so this monitor does not consume the status report.
    """
    mongo_uri = mongo_uri or os.getenv("MONGO_URI")
    if not mongo_uri:
        main_logger("error", "Cannot check failed messages: MONGO_URI is not set")
        return

    client = None
    try:
        client = MongoClient(mongo_uri)
        sqs = sqs_connector()
        queue_url = sqs.get_queue_url(QueueName="status")["QueueUrl"]
        response = sqs.receive_message(
            QueueUrl=queue_url,
            MaxNumberOfMessages=10,
            WaitTimeSeconds=1,
        )
        for message in response.get("Messages", []):
            try:
                body = json.loads(message["Body"])
                if body.get("status") in {"error", "failed"}:
                    main_logger(
                        "error",
                        f"Task {body.get('task_id', 'unknown')} for "
                        f"{body.get('worker', 'unknown')} failed: "
                        f"{body.get('error') or 'Task failed'}",
                    )
            except (KeyError, TypeError, ValueError) as exc:
                main_logger("error", f"Cannot read SQS status message: {exc}")
            finally:
                if "ReceiptHandle" in message:
                    sqs.change_message_visibility(
                        QueueUrl=queue_url,
                        ReceiptHandle=message["ReceiptHandle"],
                        VisibilityTimeout=0,
                    )

        database = client["Poznan"]
        for collection_name in ("Events", "Status"):
            errors = database[collection_name].find(
                {"status": {"$in": ["error", "failed"]}},
                {"_id": 0, "task_id": 1, "worker": 1, "error": 1},
            )
            for document in errors:
                main_logger(
                    "error",
                    f"Task {document.get('task_id', 'unknown')} for "
                    f"{document.get('worker', 'unknown')} failed in "
                    f"{collection_name}: {document.get('error') or 'Task failed'}",
                )
    except Exception as exc:
        main_logger("error", f"Cannot check failed messages: {exc}")
    finally:
        if client is not None:
            client.close()
