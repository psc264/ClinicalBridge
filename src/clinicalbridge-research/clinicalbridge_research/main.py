"""
ClinicalBridge Research Backend Application
===========================================

This module serves as the entry point for the ClinicalBridge
Research Backend, implemented using Python FastAPI.

The Research Backend simulates an external biomedical research
data platform that receives normalized clinical information
from the ClinicalBridge HL7 Middleware.

Supported clinical message types:
    ADT^A01 - Patient admissions
    ORM^O01 - Clinical laboratory orders
    ORU^R01 - Laboratory observation results

Primary responsibilities:
    - Initialize the FastAPI application.
    - Register clinical data ingestion endpoints.
    - Register clinical record retrieval endpoints.
    - Configure Cross-Origin Resource Sharing (CORS).
    - Expose an HTTP health-check endpoint.
    - Provide application metadata for API documentation.

Clinical data flow:
    EHR Simulator
        -> HL7 Middleware
        -> Research Backend
        -> PostgreSQL

Dashboard data flow:
    React Dashboard
        -> Research Backend REST API
        -> PostgreSQL

The Research Backend validates incoming normalized clinical
records using Pydantic schemas and delegates persistence
to the repository layer.

Database connections and sessions are managed separately
through the database module.

All patient information and clinical data used in this
demonstration environment are synthetic.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from clinicalbridge_research.ingestion import router as ingestion_router
from clinicalbridge_research.records import router as records_router


# ---------------------------------------------------------
# FastAPI Application Configuration
# ---------------------------------------------------------

# Initialize the Research Backend application.
#
# The application metadata is used by FastAPI when
# generating OpenAPI documentation.

app = FastAPI(
    title="ClinicalBridge Research Backend",
    description="Biomedical research data ingestion and storage API",
    version="0.1.0",
)


# ---------------------------------------------------------
# API Router Registration
# ---------------------------------------------------------

# Register the clinical data ingestion API.
#
# Example endpoint:
#     POST /api/ingestion/clinical
#
# Receives normalized clinical records from the middleware.

app.include_router(ingestion_router)


# Register the clinical records API.
#
# Example endpoints:
#     GET /api/records/messages
#     GET /api/records/messages-page
#     GET /api/records/messages/{message_id}
#
# Provides record retrieval, pagination, and filtering
# for the React dashboard.

app.include_router(records_router)


# ---------------------------------------------------------
# Cross-Origin Resource Sharing (CORS)
# ---------------------------------------------------------

# CORS controls which browser origins are permitted
# to access the Research Backend through cross-origin
# HTTP requests.
#
# Local React development:
#     localhost:5173
#     127.0.0.1:5173
#
# Containerized React frontend:
#     localhost:8085
#     127.0.0.1:8085
#
# These origins are explicitly allowed for local
# development and Docker-based testing.
#
# Production deployment will require updating this
# configuration to use the public frontend origin.

app.add_middleware(
    CORSMiddleware,

    # Browser origins permitted to access the API.
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8085",
        "http://127.0.0.1:8085",
    ],

    # The dashboard currently does not use
    # cross-origin credentialed requests.
    allow_credentials=False,

    # Allow browser-based GET requests.
    #
    # The middleware's server-to-server POST requests
    # are not governed by browser CORS restrictions.
    allow_methods=["GET"],

    # Permit the Content-Type request header.
    allow_headers=["Content-Type"],
)


# ---------------------------------------------------------
# System Health Endpoint
# ---------------------------------------------------------

@app.get("/health", tags=["System"])
async def health() -> dict[str, str]:
    """
    Return the Research Backend application's health status.

    HTTP Method:
        GET

    Endpoint:
        /health

    Returns:
        dict[str, str]:
            Dictionary containing the service identifier
            and application health status.

    Example response:
        {
            "service": "clinicalbridge-research",
            "status": "healthy"
        }

    Purpose:
        Provides a lightweight endpoint for checking
        whether the Research Backend HTTP application
        is responding.

    Notes:
        This endpoint does not perform a database query.

        A successful response confirms that the FastAPI
        application is available, but does not independently
        verify PostgreSQL connectivity or ingestion success.

        Additional readiness checks may be introduced
        before production deployment.
    """

    return {
        "service": "clinicalbridge-research",
        "status": "healthy",
    }