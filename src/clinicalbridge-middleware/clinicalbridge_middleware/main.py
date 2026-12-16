"""
ClinicalBridge HL7 Middleware Application
=========================================

This module serves as the entry point for the ClinicalBridge
HL7 integration middleware.

The middleware receives HL7 v2.5.1 messages from the simulated
Electronic Health Record (EHR) system using the Minimal Lower
Layer Protocol (MLLP) over TCP.

Supported message types:
    ADT^A01 - Patient admission
    ORM^O01 - Clinical laboratory order
    ORU^R01 - Laboratory observation/result

Primary responsibilities:
    - Initialize the FastAPI application.
    - Configure the HL7 MLLP listener.
    - Start and stop the listener with the application.
    - Route incoming HL7 messages to Hl7MessageHandler.
    - Expose an HTTP health endpoint.

Clinical data flow:
    EHR Simulator
        -> MLLP Server
        -> HL7 Message Handler
        -> HL7 Parser
        -> Data Transformer
        -> Research Backend
        -> PostgreSQL

The middleware does not persist clinical records directly.
Normalized data is forwarded to the Research Backend through
its REST API.

HL7 acknowledgments are returned to the sending EHR Simulator.

All clinical information in the demonstration environment
is synthetically generated.
"""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI

from clinicalbridge_middleware.message_handler import Hl7MessageHandler
from clinicalbridge_middleware.mllp_server import MllpServer


# ---------------------------------------------------------
# Application Logging
# ---------------------------------------------------------

# Configure basic application logging.
#
# INFO-level logging provides visibility into middleware
# startup, message processing, and operational events.

logging.basicConfig(level=logging.INFO)


# ---------------------------------------------------------
# MLLP Listener Configuration
# ---------------------------------------------------------

# Read MLLP network settings from environment variables.
#
# Local development defaults:
#     MLLP_HOST = 127.0.0.1
#     MLLP_PORT = 2575
#
# Docker deployment:
#     MLLP_HOST = 0.0.0.0
#     MLLP_PORT = 2575
#
# Environment variables allow the same application code
# to run locally or inside a Docker container.
#
# 127.0.0.1 binds the listener to the local loopback interface.
# 0.0.0.0 binds the listener to all available IPv4 interfaces.

MLLP_HOST = os.getenv("MLLP_HOST", "127.0.0.1")
MLLP_PORT = int(os.getenv("MLLP_PORT", "2575"))


# ---------------------------------------------------------
# FastAPI Application Lifecycle
# ---------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage the lifecycle of the HL7 MLLP server.

    This function is executed by FastAPI during application
    startup and shutdown.

    Startup sequence:
        1. Create an Hl7MessageHandler instance.
        2. Create the MLLP TCP server.
        3. Register the message handler callback.
        4. Start listening for incoming HL7 messages.

    Shutdown sequence:
        1. Stop the MLLP server.
        2. Release the TCP listener and associated resources.

    Args:
        app:
            The FastAPI application instance.

    Yields:
        None:
            Transfers control to FastAPI while the application
            remains operational.

    Notes:
        The MLLP listener and HTTP API run within the same
        application lifecycle.

        The try/finally block ensures the MLLP server receives
        a shutdown request when the application exits normally.
    """

    # Create the component responsible for parsing, validating,
    # transforming, and forwarding incoming HL7 messages.
    handler = Hl7MessageHandler()

    # Initialize the MLLP TCP server.
    #
    # The handler.handle method is registered as the callback
    # for processing incoming HL7 messages.
    server = MllpServer(
        host=MLLP_HOST,
        port=MLLP_PORT,
        message_handler=handler.handle,
    )

    # Start accepting incoming HL7 connections.
    await server.start()

    try:
        # Allow FastAPI to serve HTTP requests while the
        # MLLP listener runs in the background.
        yield

    finally:
        # Stop the MLLP listener during application shutdown.
        await server.stop()


# ---------------------------------------------------------
# FastAPI Application Configuration
# ---------------------------------------------------------

app = FastAPI(
    title="ClinicalBridge Middleware",
    description=(
        "HL7 MLLP interface engine and integration monitoring API"
    ),
    version="0.1.0",
    lifespan=lifespan,
)


# ---------------------------------------------------------
# System Health Endpoint
# ---------------------------------------------------------

@app.get("/health", tags=["System"])
async def health() -> dict[str, str]:
    """
    Return the middleware application's health status.

    HTTP Method:
        GET

    Endpoint:
        /health

    Returns:
        dict[str, str]:
            A dictionary containing the service identifier
            and application health status.

    Example response:
        {
            "service": "clinicalbridge-middleware",
            "status": "healthy"
        }

    Notes:
        This endpoint confirms that the HTTP application
        is responding.

        It does not independently verify:
            - Connectivity to the Research Backend.
            - PostgreSQL availability.
            - Successful end-to-end HL7 transmission.

        These dependencies require separate integration
        or readiness checks.
    """

    return {
        "service": "clinicalbridge-middleware",
        "status": "healthy",
    }