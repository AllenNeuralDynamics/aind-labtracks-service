"""Test routes"""

from unittest.mock import patch

import pyodbc
import pytest
from sqlalchemy.exc import DBAPIError


class TestHealthcheckRoute:
    """Test healthcheck responses."""

    def test_get_health(self, client):
        """Tests a good response"""
        response = client.get("/healthcheck")
        assert 200 == response.status_code
        assert "OK" == response.json()["status"]


class TestSubjectRoute:
    """Test subject responses."""

    def test_get_200_subject(
        self, client, get_labtracks_session, test_labtracks_subject
    ):
        """Tests a good response"""
        response = client.get("/subject/632269")
        assert 200 == response.status_code
        assert [
            test_labtracks_subject.model_dump(mode="json")
        ] == response.json()

    def test_get_200_subject_by_protocol_number(
        self, client, get_labtracks_session, test_labtracks_subject
    ):
        """Tests a good response"""
        response = client.get("/subject_by_protocol_number/2116")
        assert 200 == response.status_code
        assert 3 == len(response.json())

    def test_500_internal_server_error(
        self, client, get_labtracks_session, caplog
    ):
        """Tests an internal server error response"""

        with patch(
            "aind_labtracks_service_server.handler.SessionHandler"
            ".get_subject_view",
            side_effect=Exception("Something went wrong"),
        ):
            response = client.get("/subject/1234")

        assert 500 == response.status_code

    def test_422_invalid_subject_id(self, client, get_labtracks_session):
        """Tests a non-numeric subject id is rejected"""
        response = client.get("/subject/TestMouse")
        assert 422 == response.status_code


class TestTasksRoute:
    """Test tasks responses."""

    def test_get_200_tasks(
        self, client, get_labtracks_session, test_labtracks_task
    ):
        """Tests a good response"""
        response = client.get("/tasks/632269")
        assert 200 == response.status_code
        assert [test_labtracks_task.model_dump(mode="json")] == response.json()

    def test_500_internal_server_error(
        self, client, get_labtracks_session, caplog
    ):
        """Tests an internal server error response"""

        with patch(
            "aind_labtracks_service_server.handler.SessionHandler"
            ".get_task_view",
            side_effect=Exception("Something went wrong"),
        ):
            response = client.get("/tasks/1234")

        assert 500 == response.status_code

    def test_503_database_error(self, client, get_labtracks_session, caplog):
        """Tests a database error returns a 503"""

        error = DBAPIError(
            "SELECT 1",
            {},
            pyodbc.Error("HY000", "[HY000] [FreeTDS]Unknown error (0)"),
        )
        with patch(
            "aind_labtracks_service_server.handler.SessionHandler"
            ".get_task_view",
            side_effect=error,
        ):
            response = client.get("/tasks/1234")

        assert 503 == response.status_code
        assert "LabTracks database error on /tasks/1234" in caplog.text

    def test_422_invalid_subject_id(self, client, get_labtracks_session):
        """Tests a non-numeric subject id is rejected"""
        response = client.get("/tasks/TestMouse")
        assert 422 == response.status_code


if __name__ == "__main__":
    pytest.main([__file__])
