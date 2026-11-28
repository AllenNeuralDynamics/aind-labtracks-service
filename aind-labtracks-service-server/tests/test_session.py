"""Tests session module"""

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


if __name__ == "__main__":
    pytest.main([__file__])
