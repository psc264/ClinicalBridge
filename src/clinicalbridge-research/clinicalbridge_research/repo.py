"""
ClinicalBridge Clinical Repository
==================================

This module manages persistence of normalized clinical records
within the ClinicalBridge Research Backend.

The repository receives validated clinical records from the
FastAPI ingestion endpoint and stores them in PostgreSQL
using SQLAlchemy ORM models.

Supported HL7 message types:
    ADT^A01 - Patient admissions
    ORM^O01 - Clinical laboratory orders
    ORU^R01 - Laboratory observation results

Primary responsibilities:
    - Detect previously processed HL7 messages.
    - Match patients using identifiers and assigning authorities.
    - Create patient records when necessary.
    - Update patient demographic information.
    - Associate clinical messages with patient records.
    - Preserve original HL7 messages.
    - Store normalized clinical information as JSONB.
    - Manage database transactions.

Database tables:
    patients
    clinical_messages

Patient identity:
    patient_id + assigning_authority

Message identity:
    source_system + source_facility + message_control_id

Clinical data flow:
    EHR Simulator
        -> HL7 Middleware
        -> Research Backend
        -> ClinicalRepository
        -> PostgreSQL

Clinical orders and laboratory observations are stored
within the normalized_data JSONB column.

This repository does not parse HL7 messages or generate
HL7 acknowledgments.

All clinical information in this demonstration is synthetic.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from clinicalbridge_research.models import ClinicalMessage, Patient
from clinicalbridge_research.schemas import ClinicalRecord


class ClinicalRepository:
    """
    Manage database persistence for normalized clinical records.

    This class encapsulates the database operations performed
    when the Research Backend receives a clinical record.

    Responsibilities:
        - Detect duplicate HL7 messages.
        - Find or create patient records.
        - Update patient demographics.
        - Associate messages with patients.
        - Persist original and normalized clinical data.

    Database operations are performed using a SQLAlchemy
    session supplied by the FastAPI database dependency.
    """

    def save(
        self,
        session: Session,
        record: ClinicalRecord,
    ) -> dict[str, str]:
        """
        Save a validated clinical record to PostgreSQL.

        Args:
            session:
                Active SQLAlchemy database session.

            record:
                Validated Pydantic ClinicalRecord containing
                source metadata, patient information, original
                HL7 content, and normalized clinical data.

        Returns:
            dict[str, str]:
                Dictionary describing the ingestion outcome.

                Possible status values:

                "stored":
                    A new clinical message was persisted.

                "duplicate":
                    A message with the same source identifiers
                    and control ID already exists.

                The response also contains:
                    - message_control_id
                    - patient_id

        Processing sequence:
            1. Extract source and patient information.
            2. Begin a database transaction.
            3. Check for duplicate message identifiers.
            4. Resolve the patient's assigning authority.
            5. Find or create the patient.
            6. Update patient demographics.
            7. Flush pending patient changes.
            8. Create the clinical message record.
            9. Commit the transaction.
           10. Return the ingestion status.

        Transaction behavior:
            All database operations occur within session.begin().

            Successful completion commits the transaction.

            Exceptions cause the transaction to roll back.

        Notes:
            Patient matching uses patient_id and
            assigning_authority.

            Duplicate detection uses source_system,
            source_facility, and message_control_id.

            Duplicate messages do not create additional
            records or update patient demographics.

            Existing patient demographics are updated using
            values supplied by the incoming clinical record.

            This repository does not independently verify
            patient identity or reconcile conflicting data.
        """

        # ---------------------------------------------------------
        # Extract Incoming Clinical Record Information
        # ---------------------------------------------------------

        source = record.source
        patient_data = record.patient

        # ---------------------------------------------------------
        # Begin Database Transaction
        # ---------------------------------------------------------

        # session.begin() commits on successful completion
        # and rolls back if an exception occurs.

        with session.begin():

            # -----------------------------------------------------
            # Check for Duplicate HL7 Messages
            # -----------------------------------------------------

            # A message is identified by the combination of:
            #
            #     source_system
            #     source_facility
            #     message_control_id
            #
            # This combination also has a database-level
            # unique constraint.

            existing_message = session.scalar(
                select(ClinicalMessage).where(
                    ClinicalMessage.source_system == source.system,
                    ClinicalMessage.source_facility == source.facility,
                    ClinicalMessage.message_control_id
                    == source.message_control_id,
                )
            )

            # If the message already exists, return its
            # duplicate status without inserting new data.

            if existing_message is not None:
                return {
                    "status": "duplicate",
                    "message_control_id": source.message_control_id,
                    "patient_id": patient_data.patient_id,
                }

            # -----------------------------------------------------
            # Resolve Patient Assigning Authority
            # -----------------------------------------------------

            # Use the authority supplied by the source system.
            # Fall back to CLINICALBRIDGE when none is provided.

            authority = (
                patient_data.assigning_authority or "CLINICALBRIDGE"
            )

            # -----------------------------------------------------
            # Find Existing Patient
            # -----------------------------------------------------

            # Patient identity is determined by:
            #
            #     patient_id
            #     assigning_authority

            patient = session.scalar(
                select(Patient).where(
                    Patient.patient_id == patient_data.patient_id,
                    Patient.assigning_authority == authority,
                )
            )

            # -----------------------------------------------------
            # Create Patient When Necessary
            # -----------------------------------------------------

            # If the patient does not exist, create a new
            # patient record using the incoming identifier.

            if patient is None:
                patient = Patient(
                    patient_id=patient_data.patient_id,
                    assigning_authority=authority,
                )

                session.add(patient)

            # -----------------------------------------------------
            # Update Patient Demographics
            # -----------------------------------------------------

            # Apply the demographic values supplied in the
            # incoming clinical record.

            patient.first_name = patient_data.first_name
            patient.last_name = patient_data.last_name
            patient.date_of_birth = patient_data.date_of_birth
            patient.sex = patient_data.sex

            # -----------------------------------------------------
            # Flush Pending Patient Changes
            # -----------------------------------------------------

            # Flush pending SQL operations so newly created
            # patients receive their database-generated ID.
            #
            # This does not commit the transaction.

            session.flush()

            # -----------------------------------------------------
            # Create Clinical Message Record
            # -----------------------------------------------------

            # Store the original HL7 message alongside
            # normalized clinical data and source metadata.
            #
            # The normalized record is serialized into a
            # JSON-compatible dictionary for PostgreSQL JSONB.

            clinical_message = ClinicalMessage(
                patient_db_id=patient.id,
                message_control_id=source.message_control_id,
                source_system=source.system,
                source_facility=source.facility,
                message_type=source.message_type,
                trigger_event=source.trigger_event,
                hl7_version=source.hl7_version,
                raw_message=record.raw_message,
                normalized_data=record.model_dump(mode="json"),
                processed_at=record.metadata.processed_at,
                transformation_version=(
                    record.metadata.transformation_version
                ),
            )

            # Add the message to the current transaction.
            session.add(clinical_message)

        # ---------------------------------------------------------
        # Return Successful Ingestion Result
        # ---------------------------------------------------------

        # Reaching this point means the transaction completed
        # successfully and the record was committed.

        return {
            "status": "stored",
            "message_control_id": source.message_control_id,
            "patient_id": patient_data.patient_id,
        }