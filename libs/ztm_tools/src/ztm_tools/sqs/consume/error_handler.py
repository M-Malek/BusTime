"""
Handle errors related to task execution
:author: @M-Malek
"""
from ztm_tools.logging.logger import main_logger
from json import dumps, loads
from ztm_tools.mongo_tools.set_work_done_in_mongo import set_work_done_in_mongo
from ztm_tools.sqs.consume.connector import get_queue_url

def error_handler(sqs, message, error=None, queue_name="events"):
    """
    Handle a message which failed after all retry attempts.
    The failed message is sent to the status queue and removed from the events queue.
    :param sqs: SQS connection
    :param message: message with all parameters
    :param error: optional error information
    :return: Nothing
    """

    # Read message id
    body = loads(message["Body"])
    task_id = body["task_id"]
    status_message = {**body, "status": "failed", "error": str(error) if error else "Task failed"}
    try:
        set_work_done_in_mongo(task_id, "failed", status_message["error"])
        status_queue_url = get_queue_url(sqs, "status")
        sqs.send_message(
            QueueUrl=status_queue_url,
            MessageBody=dumps(status_message, default=str),
        )
        events_queue_url = get_queue_url(sqs, queue_name)
        sqs.delete_message(
            QueueUrl=events_queue_url,
            ReceiptHandle=message["ReceiptHandle"]
        )
        main_logger("error", f"Task {task_id} failed after all attempts; failure reported.")
    except Exception as exc:
        main_logger("error", f"Error handler failed for task {task_id}: {exc}")
        raise
