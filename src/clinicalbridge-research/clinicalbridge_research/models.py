"""
ClinicalBridge Research Database Models
=======================================

This module defines the SQLAlchemy ORM models used by the
ClinicalBridge Research Backend.

The Research Backend simulates an external biomedical research
platform that receives normalized clinical information from
the ClinicalBridge HL7 Middleware.

Supported clinical message types:
    ADT^A01 - Patient admissions
    ORM^O01 - Clinical laboratory orders
    ORU^R01 - Laboratory observation results

Database tables:
    patients:
        Stores patient identifiers and demographic information.

    clinical_messages:
        Stores received HL7 messages, source metadata,
        normalized clinical data, and processing information.

Database relationships:
    One Patient -> Many ClinicalMessages

Clinical data flow:
    EHR Simulator
        -> HL7 Middleware
        -> Research Backend
        -> SQLAlchemy ORM
        -> PostgreSQL

Clinical orders and laboratory observations are currently
stored within the normalized_data JSONB column.

Separate relational tables for orders and observations
are not implemented in this version.

Database schema changes are managed through Alembic migrations.

All clinical information in this demonstration is synthetic.
"""

from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from clinicalbridge_research.db import Base


# ---------------------------------------------------------
# Patient Model
# ---------------------------------------------------------

class Patient(Base):
    """
    Represent a patient stored in the Research Backend.

    Database table:
        patients

    Responsibilities:
        - Store patient identifiers.
        - Preserve assigning authority information.
        - Store patient demographics.
        - Associate patients with received clinical messages.

    Patient identity:
        A patient is uniquely identified by the combination
        of patient_id and assigning_authority.

    Relationships:
        One patient may have multiple clinical messages.

    Notes:
        The database uses an internal integer primary key.

        The external patient identifier is stored separately
        because identifiers may originate from different
        sending systems or assigning authorities.
    """

    # -----------------------------------------------------
    # Table Configuration
    # -----------------------------------------------------

    __tablename__ = "patients"

    # -----------------------------------------------------
    # Primary Key
    # -----------------------------------------------------

    # Internal database identifier.
    #
    # This value is independent of the patient identifier
    # supplied by the originating clinical system.

    id: Mapped[int] = mapped_column(primary_key=True)

    # -----------------------------------------------------
    # Patient Identification
    # -----------------------------------------------------

    # Patient identifier received from the HL7 PID segment.
    patient_id: Mapped[str] = mapped_column(String(100))

    # Authority responsible for assigning the patient ID.
    #
    # The default value identifies the ClinicalBridge
    # synthetic EHR environment.
    assigning_authority: Mapped[str] = mapped_column(
        String(100),
        default="CLINICALBRIDGE",
    )

    # -----------------------------------------------------
    # Patient Demographics
    # -----------------------------------------------------

    # Patient first name.
    first_name: Mapped[str | None] = mapped_column(String(100))

    # Patient last name.
    last_name: Mapped[str | None] = mapped_column(String(100))

    # Date of birth stored as a PostgreSQL DATE.
    date_of_birth: Mapped[date | None] = mapped_column(Date)

    # Administrative sex value received from HL7.
    sex: Mapped[str | None] = mapped_column(String(1))

    # -----------------------------------------------------
    # Database Constraints
    # -----------------------------------------------------

    # Prevent duplicate patient identities within the
    # same assigning authority.
    #
    # The same patient_id may exist under different
    # assigning authorities.

    __table_args__ = (
        UniqueConstraint(
            "patient_id",
            "assigning_authority",
            name="uq_patient_identifier",
        ),
    )

    # -----------------------------------------------------
    # Clinical Message Relationship
    # -----------------------------------------------------

    # Establish a one-to-many relationship between
    # Patient and ClinicalMessage.
    #
    # back_populates keeps the ORM relationship
    # synchronized with ClinicalMessage.patient.

    messages: Mapped[list["ClinicalMessage"]] = relationship(
        back_populates="patient"
    )


# ---------------------------------------------------------
# Clinical Message Model
# ---------------------------------------------------------

class ClinicalMessage(Base):
    """
    Represent an HL7 clinical message stored by the Research Backend.

    Database table:
        clinical_messages

    Responsibilities:
        - Associate each message with a patient.
        - Preserve the original HL7 message.
        - Store normalized clinical information.
        - Record sending system metadata.
        - Track message processing information.
        - Support message retrieval and inspection.

    Supported message types:
        ADT^A01:
            Patient admission information.

        ORM^O01:
            Clinical laboratory order information.

        ORU^R01:
            Laboratory observation results.

    Relationships:
        Each clinical message references one Patient record.

    Duplicate prevention:
        The combination of source_system, source_facility,
        and message_control_id must be unique.

    Notes:
        The normalized_data JSONB column supports different
        clinical message structures without requiring a
        separate database table for every message type.
    """

    # -----------------------------------------------------
    # Table Configuration
    # -----------------------------------------------------

    __tablename__ = "clinical_messages"

    # -----------------------------------------------------
    # Primary Key
    # -----------------------------------------------------

    # Internal database identifier for the clinical message.
    id: Mapped[int] = mapped_column(primary_key=True)

    # -----------------------------------------------------
    # Patient Foreign Key
    # -----------------------------------------------------

    # References the internal primary key of the patient
    # associated with this clinical message.

    patient_db_id: Mapped[int] = mapped_column(
        ForeignKey("patients.id")
    )

    # -----------------------------------------------------
    # HL7 Message Identification
    # -----------------------------------------------------

    # Unique message control identifier from MSH-10.
    message_control_id: Mapped[str] = mapped_column(String(100))

    # Sending application identifier from MSH-3.
    source_system: Mapped[str] = mapped_column(String(100))

    # Sending facility identifier from MSH-4.
    source_facility: Mapped[str] = mapped_column(String(100))

    # -----------------------------------------------------
    # HL7 Message Classification
    # -----------------------------------------------------

    # HL7 message category, such as ADT, ORM, or ORU.
    message_type: Mapped[str] = mapped_column(String(20))

    # HL7 trigger event, such as A01, O01, or R01.
    trigger_event: Mapped[str] = mapped_column(String(20))

    # HL7 version, such as 2.5.1.
    hl7_version: Mapped[str] = mapped_column(String(20))

    # -----------------------------------------------------
    # Clinical Message Content
    # -----------------------------------------------------

    # Preserve the original HL7 message exactly as received
    # by the Research Backend.
    #
    # TEXT supports variable-length message content.

    raw_message: Mapped[str] = mapped_column(Text)

    # Store normalized clinical information using PostgreSQL JSONB.
    #
    # The structure contains common fields such as:
    #
    #     source
    #     patient
    #     metadata
    #     raw_message
    #
    # Optional sections include:
    #
    #     order:
    #         Clinical order information from ORM messages.
    #
    #     observation:
    #         Laboratory results from ORU messages.
    #
    # JSONB supports structured JSON storage and querying.

    normalized_data: Mapped[dict[str, Any]] = mapped_column(JSONB)

    # -----------------------------------------------------
    # Processing Metadata
    # -----------------------------------------------------

    # Timestamp indicating when the message was processed.
    #
    # timezone=True enables timezone-aware datetime storage.

    processed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True)
    )

    # Version of the middleware transformation logic
    # used to normalize the message.
    transformation_version: Mapped[str] = mapped_column(String(20))

    # -----------------------------------------------------
    # Patient Relationship
    # -----------------------------------------------------

    # Establish the many-to-one relationship to Patient.
    #
    # This relationship corresponds to Patient.messages.

    patient: Mapped["Patient"] = relationship(
        back_populates="messages"
    )

    # -----------------------------------------------------
    # Database Constraints
    # -----------------------------------------------------

    # Prevent storing multiple messages with the same
    # control ID from the same sending application and facility.
    #
    # Different source systems may independently generate
    # identical control IDs without violating this constraint.

    __table_args__ = (
        UniqueConstraint(
            "source_system",
            "source_facility",
            "message_control_id",
            name="uq_source_message_control",
        ),
    )