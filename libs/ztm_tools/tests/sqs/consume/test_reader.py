"""Mocked SQS reader and consumer tests; these tests never contact AWS/ElasticMQ."""

import json

import pytest

from ztm_tools.sqs.consume import consumer as consumer_module
from ztm_tools.sqs.consume.error_handler import error_handler
from ztm_tools.sqs.consume.reader import sqs_message_reader


class FakeSQS:
    def __init__(self, messages=None):
        self.messages = messages or []
        self.sent = []
        self.deleted = []
        self.visibility_changes = []

    def get_queue_url(self, QueueName):
        return {"QueueUrl": f"https://sqs.local/{QueueName}"}

    def receive_message(self, **kwargs):
        return {"Messages": self.messages}

    def change_message_visibility(self, **kwargs):
        self.visibility_changes.append(kwargs)

    def send_message(self, **kwargs):
        self.sent.append(kwargs)
        return {"MessageId": "fake-status-message-id"}

    def delete_message(self, **kwargs):
        self.deleted.append(kwargs)


class StopConsumer(BaseException):
    """Stops the production infinite consumer loop after one mocked message."""


def event_message(worker="m2", task="schedules", payload_extra=None):
    payload = {"task": task}
    payload.update(payload_extra or {})
    return {
        "MessageId": "fake-event-message-id",
        "ReceiptHandle": "fake-receipt-handle",
        "Body": json.dumps({
            "task_id": "261121m4j0001",
            "source": "m4",
            "worker": worker,
            "date": "2026-11-21T12:00:00Z",
            "status": "pending",
            "payload": payload,
        }),
    }


def test_reader_returns_message_for_requested_worker():
    expected = event_message(worker="m2")
    sqs = FakeSQS([event_message(worker="m3"), expected])

    result = sqs_message_reader(sqs, "events", "m2")

    assert result == expected
    assert sqs.visibility_changes == [{
        "QueueUrl": "https://sqs.local/events",
        "ReceiptHandle": "fake-receipt-handle",
        "VisibilityTimeout": 30,
    }]


def test_reader_returns_none_when_queue_only_has_other_workers():
    sqs = FakeSQS([event_message(worker="m3")])

    result = sqs_message_reader(sqs, "events", "m2")

    assert result is None
    assert len(sqs.visibility_changes) == 1
    assert sqs.visibility_changes[0]["VisibilityTimeout"] == 30


def test_consumer_executes_event_and_reports_success(monkeypatch):
    message = event_message(worker="m2", payload_extra={"url": "https://example.test/feed.zip"})
    sqs = FakeSQS()
    called = []
    status_updates = []
    reader_results = iter([message])

    monkeypatch.setattr(consumer_module, "sqs_connector", lambda: sqs)
    monkeypatch.setattr(consumer_module, "main_logger", lambda *args: None)
    monkeypatch.setattr(consumer_module, "get_task_status", lambda task_id: "pending")
    monkeypatch.setattr(
        consumer_module,
        "set_work_done_in_mongo",
        lambda task_id, status: status_updates.append((task_id, status)),
    )

    def read_once(*args):
        try:
            return next(reader_results)
        except StopIteration:
            raise StopConsumer()

    monkeypatch.setattr(consumer_module, "sqs_message_reader", read_once)

    def schedules(url):
        called.append(url)

    with pytest.raises(StopConsumer):
        consumer_module.message_consumer("m2", "events", {"schedules": schedules})

    assert called == ["https://example.test/feed.zip"]
    assert status_updates == [("261121m4j0001", "accomplished")]
    assert sqs.deleted == [{
        "QueueUrl": "https://sqs.local/events",
        "ReceiptHandle": "fake-receipt-handle",
    }]
    assert len(sqs.sent) == 1
    status = json.loads(sqs.sent[0]["MessageBody"])
    assert sqs.sent[0]["QueueUrl"] == "https://sqs.local/status"
    assert status["task_id"] == "261121m4j0001"
    assert status["source"] == "m4"
    assert status["worker"] == "m2"
    assert status["payload"] == {
        "task": "schedules",
        "url": "https://example.test/feed.zip",
    }
    assert status["status"] == "accomplished"
    assert status["error"] is None


def test_consumer_redelivery_does_not_execute_accomplished_task(monkeypatch):
    message = event_message(worker="m3", task="statistic")
    sqs = FakeSQS()
    calls = []
    reader_results = iter([message])

    monkeypatch.setattr(consumer_module, "sqs_connector", lambda: sqs)
    monkeypatch.setattr(consumer_module, "main_logger", lambda *args: None)
    monkeypatch.setattr(
        consumer_module,
        "get_task_status",
        lambda task_id: "accomplished",
    )
    monkeypatch.setattr(
        consumer_module,
        "operation_decoder",
        lambda *args: calls.append(args) or True,
    )

    def read_once(*args):
        try:
            return next(reader_results)
        except StopIteration:
            raise StopConsumer()

    monkeypatch.setattr(consumer_module, "sqs_message_reader", read_once)

    with pytest.raises(StopConsumer):
        consumer_module.message_consumer("m3", "events", {"statistic": lambda: None})

    assert calls == []
    assert len(sqs.sent) == 1
    assert len(sqs.deleted) == 1


def test_consumer_retries_failed_operation_and_reports_failure(monkeypatch):
    message = event_message(worker="m2")
    sqs = FakeSQS()
    attempts = []
    reported_failures = []
    reader_results = iter([message])

    monkeypatch.setattr(consumer_module, "sqs_connector", lambda: sqs)
    monkeypatch.setattr(consumer_module, "main_logger", lambda *args: None)
    monkeypatch.setattr(consumer_module, "get_task_status", lambda task_id: "pending")
    monkeypatch.setattr(
        consumer_module,
        "operation_decoder",
        lambda *args: attempts.append(args) or False,
    )
    monkeypatch.setattr(
        consumer_module,
        "error_handler",
        lambda sqs_client, msg, error, queue: reported_failures.append(
            (sqs_client, msg, error, queue)
        ),
    )

    def read_once(*args):
        try:
            return next(reader_results)
        except StopIteration:
            raise StopConsumer()

    monkeypatch.setattr(consumer_module, "sqs_message_reader", read_once)

    with pytest.raises(StopConsumer):
        consumer_module.message_consumer("m2", "events", {"schedules": lambda: None})

    assert len(attempts) == 3
    assert reported_failures == [(
        sqs,
        message,
        "Operation schedules failed after 3 attempts",
        "events",
    )]
    assert sqs.sent == []
    assert sqs.deleted == []


def test_error_handler_records_and_reports_failed_message(monkeypatch):
    message = event_message(worker="m2")
    sqs = FakeSQS()
    updates = []
    monkeypatch.setattr(
        "ztm_tools.sqs.consume.error_handler.set_work_done_in_mongo",
        lambda task_id, status, error=None: updates.append((task_id, status, error)),
    )
    monkeypatch.setattr(
        "ztm_tools.sqs.consume.error_handler.main_logger",
        lambda *args: None,
    )

    error_handler(sqs, message, RuntimeError("synthetic failure"), "events")

    assert updates == [("261121m4j0001", "failed", "synthetic failure")]
    assert len(sqs.sent) == 1
    reported = json.loads(sqs.sent[0]["MessageBody"])
    assert sqs.sent[0]["QueueUrl"] == "https://sqs.local/status"
    assert reported["task_id"] == "261121m4j0001"
    assert reported["status"] == "failed"
    assert reported["error"] == "synthetic failure"
    assert sqs.deleted == [{
        "QueueUrl": "https://sqs.local/events",
        "ReceiptHandle": "fake-receipt-handle",
    }]
