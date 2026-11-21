"""
Main function to connect to SQS Messages queue
:author: @M-Malek
"""
import boto3
from os import getenv

def sqs_connector():
    """
    Function to collect SQS messages from SQS Messages queue for given worker
    :param queue: str, name of queue
    :return: dict, all messages from SQS queue for given worker
    """

    attempts = 3
    last_error = None
    for _ in range(attempts):
        try:
            return boto3.client(
                "sqs",
                endpoint_url=getenv("S3_ENDPOINT"),
                region_name=getenv("SQS_REGION_NAME", "elasticmq"),
                aws_access_key_id=getenv("AWS_ACCESS_KEY_ID", "x"),
                aws_secret_access_key=getenv("AWS_SECRET_ACCESS_KEY", "x"),
            )
        except Exception as e:
            last_error = e
    raise ConnectionError(f"Could not create SQS client after {attempts} attempts") from last_error
