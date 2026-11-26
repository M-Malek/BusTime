"""
Main function to collect and handle SQS Messages
:author: @M-Malek
"""
from ztm_tools.sqs.consume.connector import get_queue_url, sqs_connector
from ztm_tools.sqs.consume.reader import sqs_message_reader
from ztm_tools.sqs.consume.operation_decoder import operation_decoder
from ztm_tools.sqs.consume.error_handler import error_handler
from ztm_tools.mongo_tools.set_work_done_in_mongo import (
    get_task_status,
    set_work_done_in_mongo,
)
from ztm_tools.logging.logger import main_logger
from json import dumps, loads

def message_consumer(worker, queue, function_map):
    """
    Function to handle SQS Messages
    :param worker: str, name of worker
    :param queue: str, name of queue
    :param function_map: dict, key-value pairs of name and function to be executed
    :return: Read and do actions from SQS Message base on function_map
    """

    queue = queue.lower()
    sqs = sqs_connector()
    queue_url = get_queue_url(sqs, queue)
    main_logger("info", f"Worker {worker} connected to SQS queue {queue}; waiting for messages")
    while True:
        message = None
        try:
            message = sqs_message_reader(sqs, queue, worker)
            if message is None:
                continue
            body = loads(message["Body"])
            task_id = body["task_id"]
            if body.get("worker") != worker:
                continue
            payload = body["payload"]
            operation = payload["task"]

            # If reporting failed after the work completed, retry only the
            # report on redelivery; do not execute the business operation twice.
            already_accomplished = get_task_status(task_id) == "accomplished"
            if not already_accomplished:
                operation_status = False
                for _ in range(3):
                    operation_status = operation_decoder(operation, function_map, payload)
                    if operation_status:
                        break

                if not operation_status:
                    error_handler(
                        sqs, message,
                        f"Operation {operation} failed after 3 attempts",
                        queue,
                    )
                    continue

            status_message = {**body, "status": "accomplished", "error": None}
            if not already_accomplished:
                set_work_done_in_mongo(task_id, "accomplished")
            status_queue_url = get_queue_url(sqs, "status")
            sqs.send_message(
                QueueUrl=status_queue_url,
                MessageBody=dumps(status_message, default=str),
            )
            sqs.delete_message(
                QueueUrl=queue_url,
                ReceiptHandle=message["ReceiptHandle"],
            )
            main_logger("info", f"Task {task_id} ({operation}) accomplished and reported")
        except Exception as exc:
            main_logger("error", f"Cannot process SQS message {message}: {exc}")
