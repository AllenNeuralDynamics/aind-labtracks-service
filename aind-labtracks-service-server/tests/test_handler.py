"""Tests for handler module"""

from unittest.mock import MagicMock, patch

import pyodbc
import pytest
from sqlalchemy.exc import DBAPIError

from aind_labtracks_service_server.handler import SessionHandler


class TestHandler:
    """Test SessionHandler"""

    def test_constructor(self, get_labtracks_session):
        """Tests class can be constructed."""
        session_handler = SessionHandler(get_labtracks_session)
        assert session_handler is not None

    def test_get_subject_view(
        self, get_labtracks_session, test_labtracks_subject
    ):
        """Tests subject view is returned correctly."""
        session_handler = SessionHandler(get_labtracks_session)
        subject = session_handler.get_subject_view(subject_id="632269")
        assert test_labtracks_subject == subject[0]

    def test_get_subject_view_by_protocol(
        self, get_labtracks_session, test_labtracks_subject
    ):
        """Tests subject view by protocol is returned correctly."""
        session_handler = SessionHandler(get_labtracks_session)
        subject = session_handler.get_subject_view_by_protocol(
            protocol_number="2116"
        )
        assert test_labtracks_subject == subject[0]

    def test_get_task_view(self, get_labtracks_session, test_labtracks_task):
        """Tests task view is returned correctly."""
        session_handler = SessionHandler(get_labtracks_session)
        tasks = session_handler.get_task_view(subject_id="632269")
        assert test_labtracks_task == tasks[0]


def _lost_connection_error(invalidated: bool = True) -> DBAPIError:
    """DBAPIError like the one SQLAlchemy raises on a dead connection"""
    return DBAPIError(
        statement="SELECT 1",
        params=None,
        orig=pyodbc.Error(
            "HY000", "[HY000] [FreeTDS][SQL Server]Unknown error (0)"
        ),
        connection_invalidated=invalidated,
    )


@patch("aind_labtracks_service_server.handler.time.sleep")
class TestExecRetry:
    """Test SessionHandler retries a query on a lost connection"""

    def test_retries_on_lost_connection(self, mock_sleep, caplog):
        """Tests a query is retried after the connection is invalidated"""
        session = MagicMock()
        rows = MagicMock()
        rows.all.return_value = ["row"]
        session.exec.side_effect = [_lost_connection_error(), rows]
        assert SessionHandler(session)._exec_all("stmt") == ["row"]
        assert session.exec.call_count == 2
        session.rollback.assert_called_once()
        mock_sleep.assert_called_once_with(1)
        assert "Retrying LabTracks query in 1s" in caplog.text

    def test_does_not_retry_other_errors(self, mock_sleep):
        """Tests errors that are not lost connections are raised"""
        session = MagicMock()
        session.exec.side_effect = _lost_connection_error(invalidated=False)
        with pytest.raises(DBAPIError):
            SessionHandler(session)._exec_all("stmt")
        assert session.exec.call_count == 1
        session.rollback.assert_not_called()
        mock_sleep.assert_not_called()

    def test_raises_after_last_retry(self, mock_sleep):
        """Tests the error is raised once all retries are used up"""
        session = MagicMock()
        session.exec.side_effect = _lost_connection_error()
        with pytest.raises(DBAPIError):
            SessionHandler(session)._exec_all("stmt")
        assert session.exec.call_count == 4
        assert [c.args[0] for c in mock_sleep.call_args_list] == [1, 2, 4]


if __name__ == "__main__":
    pytest.main([__file__])
