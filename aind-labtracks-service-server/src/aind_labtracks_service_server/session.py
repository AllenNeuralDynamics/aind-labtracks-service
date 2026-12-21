"""Module to handle LabTracks database session"""

import logging

from sqlalchemy import event
from sqlalchemy.engine import ExceptionContext
from sqlalchemy.orm import sessionmaker
from sqlmodel import Session, create_engine

from aind_labtracks_service_server.configs import Settings

# Settings will be pulled from env
settings = Settings()

engine = create_engine(
    url=settings.db_connection_str,
    isolation_level="AUTOCOMMIT",
    # Open connections in autocommit mode. Otherwise pyodbc turns
    # autocommit off while connecting, which FreeTDS can fail to do under
    # concurrent connects ("Could not change transaction status"), only for
    # SQLAlchemy to turn it back on.
    # Give up on a login after 10 seconds instead of FreeTDS's default.
    connect_args={"autocommit": True, "timeout": 10},
    pool_pre_ping=True,
    pool_recycle=1800,
)


@event.listens_for(engine, "handle_error")
def mark_freetds_disconnect(context: ExceptionContext) -> None:
    """Treat FreeTDS "Unknown error (0)" as a lost connection so the pool
    replaces the connection instead of reusing it."""
    error = context.original_exception
    if (
        isinstance(error, engine.dialect.loaded_dbapi.Error)
        and error.args
        and error.args[0] == "HY000"
        and "Unknown error (0)" in str(error)
    ):
        logging.warning(
            f"Treating LabTracks error as a lost connection: {error}"
        )
        context.is_disconnect = True


session_local = sessionmaker(
    bind=engine, class_=Session, expire_on_commit=False
)


def get_session():
    """
    Yield a session object. This will automatically close the session when
    finished.
    """
    session = session_local()
    try:
        yield session
    finally:
        session.close()
