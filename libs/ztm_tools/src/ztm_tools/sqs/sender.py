"""Send message to SQS queue"""
import json
from os import getenv

import boto3
from ztm_tools.logging.logger import main_logger

def send_message(message_set: dict, queue: str):
    """
    Send event to SQS
    :param message_set: dict, ready by func message_creator dictionary with SQS message
    :param queue: str, SQS queue name
    :return: error_logs: list of error messages
    """
    queue_name = str(queue).lower()
    if queue_name not in {"events", "status"}:
        raise ValueError(f"Unsupported SQS queue: {queue}")
    message_body = message_set
    sqs_attempts = 5
    error_logs = []
    while sqs_attempts > 0:
        try:
            sqs = boto3.client(
                "sqs",
                endpoint_url=getenv("S3_ENDPOINT"),
                region_name=getenv("SQS_REGION_NAME", "elasticmq"),
                aws_access_key_id=getenv("AWS_ACCESS_KEY_ID", "x"),
                aws_secret_access_key=getenv("AWS_SECRET_ACCESS_KEY", "x"),
            )
            queue_url = sqs.get_queue_url(QueueName=queue_name)["QueueUrl"]
            response = sqs.send_message(
                QueueUrl=queue_url,
                MessageBody=json.dumps(message_body, default=str),
            )
            main_logger("info", f"New SQS message for {message_set} created. ID: "
                                f"{response['MessageId']}")
            return error_logs
        except Exception as e:
            error_logs.append(e)
            main_logger("warning", f"Sending SQS message to {queue_name} failed; "
                                   f"attempts left after this: {sqs_attempts - 1}: {e}")
            sqs_attempts -= 1

    main_logger("error", f"SQS message {message_set.get('task_id')} could not be sent to {queue_name}")
    return error_logs
