"""SQS client construction tests using a mocked boto3 client."""

from ztm_tools.sqs.consume import connector as connector_module


def test_connector_uses_project_sqs_configuration(monkeypatch):
    expected_client = object()
    calls = []

    def fake_client(service_name, **kwargs):
        calls.append((service_name, kwargs))
        return expected_client

    monkeypatch.setenv("SQS_ENDPOINT", "http://localhost:9324")
    monkeypatch.setenv("SQS_REGION_NAME", "elasticmq")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "test-key")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "test-secret")
    monkeypatch.setattr(connector_module.boto3, "client", fake_client)

    result = connector_module.sqs_connector()

    assert result is expected_client
    assert calls == [(
        "sqs",
        {
            "endpoint_url": "http://localhost:9324",
            "region_name": "elasticmq",
            "aws_access_key_id": "test-key",
            "aws_secret_access_key": "test-secret",
        },
    )]


def test_connector_raises_after_client_creation_failures(monkeypatch):
    calls = []

    def fail_client(*args, **kwargs):
        calls.append(1)
        raise RuntimeError("synthetic connection setup failure")

    monkeypatch.setattr(connector_module.boto3, "client", fail_client)

    try:
        connector_module.sqs_connector()
    except ConnectionError as error:
        assert isinstance(error.__cause__, RuntimeError)
    else:
        raise AssertionError("sqs_connector should raise after three failed attempts")

    assert len(calls) == 3
