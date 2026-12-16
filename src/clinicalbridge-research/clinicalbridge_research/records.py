"""
ClinicalBridge Research Clinical Records API
============================================

This module provides REST endpoints for retrieving clinical
messages stored in the ClinicalBridge Research Backend.

The Research Backend receives normalized HL7 v2.5.1 messages
from the integration middleware and persists them in PostgreSQL.

Supported message types:
    ADT^A01 - Patient admissions
    ORM^O01 - Clinical laboratory orders
    ORU^R01 - Laboratory observation results

Primary responsibilities:
    - Retrieve recently processed clinical messages.
    - Support server-side pagination.
    - Filter messages by HL7 message type.
    - Search patient identifiers and names.
    - Search HL7 message control identifiers.
    - Return total matching record counts.
    - Retrieve individual clinical message details.

API endpoints:
    GET /api/records/messages
        Retrieve the latest clinical messages.

    GET /api/records/messages-page
        Retrieve paginated and filtered clinical messages.

    GET /api/records/messages/{message_id}
        Retrieve a specific clinical message.

Database tables:
    patients
    clinical_messages

Clinical messages are associated with patient records
through a SQLAlchemy foreign-key relationship.

The React dashboard uses these endpoints to display,
filter, paginate, and inspect clinical messages.

All clinical data in this demonstration is synthetic.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, or_
from sqlalchemy.orm import Session

from clinicalbridge_research.db import get_db
from clinicalbridge_research.models import ClinicalMessage, Patient


# ---------------------------------------------------------
# Clinical Records API Router
# ---------------------------------------------------------

router = APIRouter(
    prefix="/api/records",
    tags=["Clinical Records"],
)


# ---------------------------------------------------------
# Retrieve Recent Clinical Messages
# ---------------------------------------------------------

@router.get("/messages")
def get_messages(
    limit: int = Query(default=50, ge=1, le=200),
    session: Session = Depends(get_db),
) -> list[dict]:
    """
    Retrieve the most recently stored clinical messages.

    HTTP Method:
        GET

    Endpoint:
        /api/records/messages

    Query Parameters:
        limit:
            Maximum number of records to return.

            Default: 50
            Minimum: 1
            Maximum: 200

    Args:
        session:
            SQLAlchemy database session supplied by FastAPI.

    Returns:
        list[dict]:
            Clinical message summaries containing:
                - Internal message ID
                - HL7 message control ID
                - Message type and trigger event
                - Sending system and facility
                - Patient identifier and name
                - Processing timestamp
                - Transformation version

    Notes:
        Messages are ordered by database ID descending.

        This endpoint does not return the original HL7
        payload or normalized JSON.

        It does not provide pagination metadata.

        The paginated endpoint is preferred for the
        React dashboard.
    """

    # Retrieve clinical messages with their associated patients.
    statement = (
        select(ClinicalMessage, Patient)
        .join(Patient, ClinicalMessage.patient_db_id == Patient.id)
        .order_by(ClinicalMessage.id.desc())
        .limit(limit)
    )

    # Execute the query.
    results = session.execute(statement).all()

    # Return lightweight message summaries.
    return [
        {
            "id": message.id,
            "message_control_id": message.message_control_id,
            "message_type": message.message_type,
            "trigger_event": message.trigger_event,
            "source_system": message.source_system,
            "source_facility": message.source_facility,
            "patient_id": patient.patient_id,
            "patient_name": (
                f"{patient.first_name or ''} "
                f"{patient.last_name or ''}"
            ).strip(),
            "processed_at": message.processed_at.isoformat(),
            "transformation_version": message.transformation_version,
        }
        for message, patient in results
    ]


# ---------------------------------------------------------
# Paginated Clinical Message Retrieval
# ---------------------------------------------------------

@router.get("/messages-page")
def get_messages_page(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    search: str = Query(default="", max_length=100),
    message_type: str = Query(default="ALL"),
    session: Session = Depends(get_db),
) -> dict:
    """
    Retrieve clinical messages using server-side pagination.

    HTTP Method:
        GET

    Endpoint:
        /api/records/messages-page

    Query Parameters:
        page:
            Requested page number.

            Default: 1
            Minimum: 1

        page_size:
            Maximum records per page.

            Default: 25
            Minimum: 1
            Maximum: 100

        search:
            Optional case-insensitive search term.

            Maximum length: 100 characters.

        message_type:
            Optional HL7 message-type filter.

            Default: ALL

            Common values:
                ALL
                ADT
                ORM
                ORU

    Returns:
        dict:
            Paginated response containing:

            items:
                Clinical message summaries.

            total:
                Total number of records matching the filters.

            page:
                Requested page number.

            page_size:
                Requested number of records per page.

            total_pages:
                Number of pages containing matching records.

    Filtering:
        Message-type filtering uses an exact database comparison.

        Text searching checks:
            - Patient identifier
            - Patient first name
            - Patient last name
            - HL7 message control ID

        Text searches are case-insensitive.

        Multiple filters are combined using AND.

        Searchable fields are combined using OR.

    Pagination:
        Uses SQL OFFSET and LIMIT.

        Records are sorted by message ID descending.

        Only the requested page is retrieved.

    Notes:
        The total count represents all matching records,
        not merely the records returned on the current page.

        Filtering occurs in PostgreSQL rather than React.

        The current implementation does not explicitly
        restrict message_type to a predefined enumeration.

        A page beyond the available range returns an
        empty items list while preserving the requested
        page number.
    """

    # -----------------------------------------------------
    # Build Database Filters
    # -----------------------------------------------------

    filters = []

    # Apply message-type filtering unless ALL is selected.
    if message_type != "ALL":
        filters.append(
            ClinicalMessage.message_type == message_type
        )

    # Apply case-insensitive text searching.
    if search.strip():
        search_pattern = f"%{search.strip()}%"

        filters.append(
            or_(
                Patient.patient_id.ilike(search_pattern),
                Patient.first_name.ilike(search_pattern),
                Patient.last_name.ilike(search_pattern),
                ClinicalMessage.message_control_id.ilike(
                    search_pattern
                ),
            )
        )

    # -----------------------------------------------------
    # Build the Paginated Query
    # -----------------------------------------------------

    # Join clinical messages with their associated patients
    # and apply the requested filters.
    base_query = (
        select(ClinicalMessage, Patient)
        .join(Patient, ClinicalMessage.patient_db_id == Patient.id)
        .where(*filters)
    )

    # -----------------------------------------------------
    # Count Matching Records
    # -----------------------------------------------------

    # Count all records matching the filters before
    # applying pagination.
    count_query = (
        select(func.count())
        .select_from(ClinicalMessage)
        .join(Patient, ClinicalMessage.patient_db_id == Patient.id)
        .where(*filters)
    )

    total = session.scalar(count_query) or 0

    # -----------------------------------------------------
    # Apply Pagination
    # -----------------------------------------------------

    # OFFSET determines how many matching records to skip.
    #
    # Example:
    #     Page 1, size 25 -> offset 0
    #     Page 2, size 25 -> offset 25
    #     Page 3, size 25 -> offset 50

    statement = (
        base_query
        .order_by(ClinicalMessage.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )

    results = session.execute(statement).all()

    # -----------------------------------------------------
    # Build Response Items
    # -----------------------------------------------------

    items = [
        {
            "id": message.id,
            "message_control_id": message.message_control_id,
            "message_type": message.message_type,
            "trigger_event": message.trigger_event,
            "source_system": message.source_system,
            "source_facility": message.source_facility,
            "patient_id": patient.patient_id,
            "patient_name": (
                f"{patient.first_name or ''} "
                f"{patient.last_name or ''}"
            ).strip(),
            "processed_at": message.processed_at.isoformat(),
            "transformation_version": message.transformation_version,
        }
        for message, patient in results
    ]

    # -----------------------------------------------------
    # Return Pagination Metadata
    # -----------------------------------------------------

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
    }


# ---------------------------------------------------------
# Retrieve an Individual Clinical Message
# ---------------------------------------------------------

@router.get("/messages/{message_id}")
def get_message(
    message_id: int,
    session: Session = Depends(get_db),
) -> dict:
    """
    Retrieve a clinical message by its internal database ID.

    HTTP Method:
        GET

    Endpoint:
        /api/records/messages/{message_id}

    Path Parameters:
        message_id:
            Internal database identifier of the message.

    Returns:
        dict:
            Detailed clinical message containing:
                - Message identification
                - HL7 message classification
                - Patient demographics
                - Sending system metadata
                - Original HL7 message
                - Normalized clinical JSON
                - Processing metadata

    Raises:
        HTTPException:
            HTTP 404 when the requested message does not exist.

    Notes:
        This endpoint is used by the React Message Inspector.

        The original HL7 payload is returned unchanged
        from its stored database representation.

        Normalized data may contain patient information,
        clinical orders, or laboratory observations.

        The endpoint does not modify database records.
    """

    # -----------------------------------------------------
    # Retrieve Message and Associated Patient
    # -----------------------------------------------------

    statement = (
        select(ClinicalMessage, Patient)
        .join(Patient, ClinicalMessage.patient_db_id == Patient.id)
        .where(ClinicalMessage.id == message_id)
    )

    result = session.execute(statement).first()

    # -----------------------------------------------------
    # Handle Missing Records
    # -----------------------------------------------------

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Clinical message not found",
        )

    message, patient = result

    # -----------------------------------------------------
    # Return Detailed Clinical Message
    # -----------------------------------------------------

    return {
        "id": message.id,
        "message_control_id": message.message_control_id,
        "message_type": message.message_type,
        "trigger_event": message.trigger_event,
        "patient": {
            "patient_id": patient.patient_id,
            "first_name": patient.first_name,
            "last_name": patient.last_name,
            "date_of_birth": (
                patient.date_of_birth.isoformat()
                if patient.date_of_birth
                else None
            ),
            "sex": patient.sex,
        },
        "source_system": message.source_system,
        "source_facility": message.source_facility,
        "raw_message": message.raw_message,
        "normalized_data": message.normalized_data,
        "processed_at": message.processed_at.isoformat(),
        "transformation_version": message.transformation_version,
    }