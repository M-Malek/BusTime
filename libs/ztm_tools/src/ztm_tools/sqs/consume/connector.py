"""
Main function to connect to SQS Messages queue
:author: @M-Malek
"""
import boto3
from os import getenv
from urllib.parse import urlsplit, urlunsplit


def get_queue_url(sqs, queue_name):
    """Resolve a queue URL using the configured endpoint host.

    ElasticMQ may return a URL containing its bind address (0.0.0.0), which
    is not reachable from another container. Keep its path but use the host
    configured on the SQS client.
    """
    queue_url = sqs.get_queue_url(QueueName=queue_name)["QueueUrl"]
    endpoint_url = getattr(getattr(sqs, "meta", None), "endpoint_url", None)
    if not endpoint_url:
        return queue_url

    queue_parts = urlsplit(queue_url)
    endpoint_parts = urlsplit(endpoint_url)
    return urlunsplit((
        endpoint_parts.scheme,
        endpoint_parts.netloc,
        queue_parts.path,
        queue_parts.query,
        queue_parts.fragment,
    ))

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
                endpoint_url=getenv("SQS_ENDPOINT", "http://localhost:9324"),
                region_name=getenv("SQS_REGION_NAME", "elasticmq"),
                aws_access_key_id=getenv("AWS_ACCESS_KEY_ID", "x"),
                aws_secret_access_key=getenv("AWS_SECRET_ACCESS_KEY", "x"),
            )
        except Exception as e:
            last_error = e
    raise ConnectionError(f"Could not create SQS client after {attempts} attempts") from last_error
