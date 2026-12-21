"""Starts and runs a FastAPI Server"""

import logging
import os

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError

from aind_labtracks_service_server import __version__ as service_version
from aind_labtracks_service_server.route import router

log_level = os.getenv("LOG_LEVEL", "INFO")
logging.basicConfig(level=log_level)

description = """
## aind-labtracks-service

Service to fetch data from LabTracks.

"""

# noinspection PyTypeChecker
app = FastAPI(
    title="aind-labtracks-service",
    description=description,
    summary="Serves data from LabTracks.",
    version=service_version,
)

# noinspection PyTypeChecker
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)
app.include_router(router)


@app.exception_handler(DBAPIError)
async def database_error_handler(
    request: Request, exc: DBAPIError
) -> JSONResponse:
    """Return 503 when a LabTracks database call fails."""
    logging.error(
        f"LabTracks database error on {request.url.path}", exc_info=exc
    )
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"detail": "LabTracks database is unavailable."},
    )
