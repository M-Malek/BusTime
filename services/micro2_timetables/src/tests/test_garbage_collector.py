from datetime import datetime, timedelta
from unittest.mock import Mock, patch

from src.garbage_collector import garbage_collector


@patch("src.garbage_collector.main_logger")
@patch("src.garbage_collector.create_mongo_connection")
@patch("src.garbage_collector.datetime")
@patch("src.garbage_collector.getenv", return_value="mongodb://test")
def test_garbage_collector_deletes_old_non_completed_entries(
    mock_getenv, mock_datetime, mock_connection, mock_logger
):
    now = datetime(2026, 12, 4, 12, 0, 0)
    mock_datetime.now.return_value = now
    collection = Mock()
    collection.delete_many.return_value.deleted_count = 3
    connection = Mock()
    connection.__getitem__.return_value.__getitem__.return_value = collection
    mock_connection.return_value = connection

    deleted_count = garbage_collector()

    assert deleted_count == 3
    collection.delete_many.assert_called_once_with({
        "last_processed_timestamp": {"$lt": now - timedelta(days=2)},
        "status": {"$ne": "COMPLETED"},
    })
    connection.close.assert_called_once_with()
    mock_logger.assert_called_once()


@patch("src.garbage_collector.main_logger")
@patch("src.garbage_collector.create_mongo_connection", return_value=None)
@patch("src.garbage_collector.getenv", return_value="mongodb://test")
def test_garbage_collector_skips_when_connection_fails(
    mock_getenv, mock_connection, mock_logger
):
    assert garbage_collector() == 0
    mock_logger.assert_called_once_with(
        "error", "Garbage collection skipped: MongoDB connection failed"
    )


@patch("src.garbage_collector.create_mongo_connection")
@patch("src.garbage_collector.getenv", return_value="mongodb://test")
def test_garbage_collector_closes_connection_when_delete_fails(
    mock_getenv, mock_connection
):
    collection = Mock()
    collection.delete_many.side_effect = RuntimeError("delete failed")
    connection = Mock()
    connection.__getitem__.return_value.__getitem__.return_value = collection
    mock_connection.return_value = connection

    try:
        garbage_collector()
    except RuntimeError as error:
        assert str(error) == "delete failed"
    else:
        raise AssertionError("Expected delete_many failure to propagate")

    connection.close.assert_called_once_with()
