"""
ClinicalBridge Research Data Ingestion API
==========================================

This module defines the clinical data ingestion endpoint
for the ClinicalBridge Research Backend.

The endpoint receives normalized clinical records from
the Python HL7 Middleware.

Supported HL7 message types:
    ADT^A01 - Patient admissions
    ORM^O01 - Clinical laboratory orders
    ORU^R01 - Laboratory observation results

Primary responsibilities:
    - Expose the clinical ingestion REST endpoint.
    - Validate incoming records using Pydantic schemas.
    - Obtain a SQLAlchemy database session.
    - Delegate persistence to ClinicalRepository.
    - Return the repository's ingestion response.

Clinical data flow:
    EHR Simulator
        -> HL7 Middleware
        -> DataTransformer
        -> ResearchClient
        -> Research Backend
        -> ClinicalRepository
        -> PostgreSQL

The ingestion endpoint does not parse raw HL7 messages.

HL7 parsing and transformation are performed by the
middleware before the record reaches this API.

The original HL7 message is preserved within the
normalized clinical record.

All patient information and clinical data used in
the demonstration environment are synthetic.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from clinicalbridge_research.db import get_db
from clinicalbridge_research.repo import ClinicalRepository
from clinicalbridge_research.schemas import ClinicalRecord


# ---------------------------------------------------------
# Clinical Ingestion API Router
# ---------------------------------------------------------

# Group clinical ingestion endpoints under /api/ingestion.
#
# The Data Ingestion tag organizes these endpoints
# in the generated FastAPI OpenAPI documentation.

router = APIRouter(
    prefix="/api/ingestion",
    tags=["Data Ingestion"],
)


# ---------------------------------------------------------
# Clinical Repository
# ---------------------------------------------------------

# The repository encapsulates database persistence logic.
#
# It is responsible for interacting with SQLAlchemy models
# and managing the storage of clinical records.
#
# The API endpoint delegates persistence rather than
# implementing database operations directly.

repository = ClinicalRepository()


# ---------------------------------------------------------
# Clinical Record Ingestion Endpoint
# ---------------------------------------------------------

@router.post("/clinical")
def ingest_clinical_record(
    record: ClinicalRecord,
    session: Session = Depends(get_db),
) -> dict[str, str]:
    """
    Receive and persist a normalized clinical record.

    HTTP Method:
        POST

    Endpoint:
        /api/ingestion/clinical

    Args:
        record:
            ClinicalRecord validated by Pydantic.

            The record contains:
                - Source system information
                - Patient demographics
                - Processing metadata
                - Original HL7 message
                - Optional clinical order information
                - Optional laboratory observation information

        session:
            SQLAlchemy database session supplied by
            FastAPI's get_db dependency.

    Returns:
        dict[str, str]:
            Repository response describing the result
            of the ingestion operation.

            A successful response may include:
                - Storage status
                - Message control identifier
                - Patient identifier

    Processing sequence:
        1. FastAPI receives the HTTP POST request.
        2. Pydantic validates the request body.
        3. FastAPI provides a database session.
        4. ClinicalRepository.save() processes the record.
        5. The repository returns the ingestion result.
        6. FastAPI serializes the response as JSON.

    Error handling:
        Invalid request data is rejected by FastAPI/Pydantic.

        Database and repository exceptions may propagate
        unless handled by another application component.

    Notes:
        This endpoint does not generate HL7 acknowledgments.

        The middleware generates acknowledgments after
        the Research Backend completes ingestion.

        The endpoint does not directly implement
        duplicate detection or patient matching.
        Those responsibilities belong to the repository.

        Authorization and rate limiting are not implemented
        in this endpoint.
    """

    # Delegate clinical record persistence to the repository.
    return repository.save(session, record)