"""
Read all messages from SQS queue for given worker
:author: @M-Malek
"""
from json import loads
from ztm_tools.sqs.consume.connector import get_queue_url

def sqs_message_reader(sqs, queue, worker):
    """
    Read message from SQS queue for given worker
    :param sqs: sqs connection
    :param queue: str, name of the queue to read messages
    :param worker: str, name of the worker
    :return: one message for this worker, or None if none is currently available
    """
    queue_url = get_queue_url(sqs, queue)
    response = sqs.receive_message(
        QueueUrl=queue_url,
        MaxNumberOfMessages=10,
        WaitTimeSeconds=5,
        # Give long-running statistics jobs time to finish before redelivery.
        VisibilityTimeout=43200,
    )
    for message in response.get("Messages", []):
        body = loads(message["Body"])
        if body.get("worker") == worker:
            return message
        sqs.change_message_visibility(
            QueueUrl=queue_url,
            ReceiptHandle=message["ReceiptHandle"],
            VisibilityTimeout=30,
        )

    # Messages for other workers stay in the queue and become visible again
    # after the visibility timeout. SQS does not support filtering by JSON body.
    return None
