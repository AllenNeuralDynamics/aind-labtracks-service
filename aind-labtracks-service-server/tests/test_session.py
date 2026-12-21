"""Tests session module"""

from unittest.mock import MagicMock, patch

import pyodbc
import pytest

from aind_labtracks_service_server.session import engine, get_session


class TestSession:
    """Test methods in Session Class"""

    def test_get_session(self):
        """Tests get_session method"""

        session = next(get_session())
        bind_url = str(session.get_bind().url)
        session.close()
        expected_bind_url = (
            "mssql+pyodbc://lb_user:***@lb_host:123/"
            "lb_db?driver=FreeTDS&tds_version=8.0"
        )
        assert expected_bind_url == bind_url

    def test_engine_pool_settings(self):
        """Tests engine is configured to survive stale connections"""

        assert engine.pool._pre_ping is True
        assert engine.pool._recycle == 1800

    def test_engine_connects_in_autocommit_mode(self):
        """Tests pyodbc is asked to open connections in autocommit mode"""

        with patch.object(
            engine.dialect.loaded_dbapi, "connect", side_effect=RuntimeError
        ) as mock_connect:
            with pytest.raises(RuntimeError):
                engine.raw_connection()
        assert mock_connect.call_args.kwargs["autocommit"] is True

    def test_engine_sets_login_timeout(self):
        """Tests pyodbc is given a 10 second login timeout"""

        with patch.object(
            engine.dialect.loaded_dbapi, "connect", side_effect=RuntimeError
        ) as mock_connect:
            with pytest.raises(RuntimeError):
                engine.raw_connection()
        assert mock_connect.call_args.kwargs["timeout"] == 10

    def test_pre_ping_reconnects_on_freetds_unknown_error(self, caplog):
        """Tests a FreeTDS "Unknown error" ping failure is a disconnect"""

        dbapi_connection = MagicMock()
        dbapi_connection.cursor.return_value.execute.side_effect = (
            pyodbc.Error(
                "HY000",
                "[HY000] [FreeTDS][SQL Server]Unknown error (0) "
                "(SQLExecDirectW)",
            )
        )
        assert engine.dialect._do_ping_w_event(dbapi_connection) is False
        assert "Treating LabTracks error as a lost connection" in caplog.text

    def test_pre_ping_raises_other_errors(self):
        """Tests other HY000 ping errors are still raised"""

        dbapi_connection = MagicMock()
        dbapi_connection.cursor.return_value.execute.side_effect = (
            pyodbc.Error("HY000", "[HY000] [FreeTDS]Unknown error (20003)")
        )
        with pytest.raises(pyodbc.Error):
            engine.dialect._do_ping_w_event(dbapi_connection)


if __name__ == "__main__":
    pytest.main([__file__])
