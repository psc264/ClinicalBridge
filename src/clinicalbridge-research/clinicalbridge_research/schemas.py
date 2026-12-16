"""
ClinicalBridge Research Data Validation Schemas
===============================================

This module defines the Pydantic validation models used by
the ClinicalBridge Research Backend.

The Research Backend receives normalized clinical records
from the HL7 Middleware through its REST ingestion API.

Supported HL7 message types:
    ADT^A01 - Patient admissions
    ORM^O01 - Clinical laboratory orders
    ORU^R01 - Laboratory observation results

Primary responsibilities:
    - Validate incoming clinical record structures.
    - Enforce required fields and minimum string lengths.
    - Validate patient demographic data types.
    - Validate clinical order information.
    - Validate laboratory observation information.
    - Reject unexpected fields.
    - Provide structured data to the repository layer.

Clinical data flow:
    EHR Simulator
        -> HL7 Middleware
        -> Research Backend
        -> Pydantic Validation
        -> ClinicalRepository
        -> PostgreSQL

These schemas define the API's expected data structure.
They do not directly interact with PostgreSQL.

All clinical information in this demonstration is synthetic.
"""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------
# HL7 Source Information
# ---------------------------------------------------------

class SourceInfo(BaseModel):
    """
    Represent the originating HL7 message information.

    Attributes:
        system:
            Sending application identifier from MSH-3.

        facility:
            Sending facility identifier from MSH-4.

        message_type:
            HL7 message category, such as ADT, ORM, or ORU.

        trigger_event:
            HL7 trigger event, such as A01, O01, or R01.

        message_control_id:
            Message identifier from MSH-10.

        hl7_version:
            HL7 version from MSH-12.

    Validation:
        All fields are required and must contain at least
        one character.

        Unexpected fields are rejected.
    """

    model_config = ConfigDict(extra="forbid")

    system: str = Field(min_length=1)
    facility: str = Field(min_length=1)
    message_type: str = Field(min_length=1)
    trigger_event: str = Field(min_length=1)
    message_control_id: str = Field(min_length=1)
    hl7_version: str = Field(min_length=1)


# ---------------------------------------------------------
# Patient Demographics
# ---------------------------------------------------------

class PatientRecord(BaseModel):
    """
    Represent normalized patient identification and demographics.

    Attributes:
        patient_id:
            Required patient identifier extracted from PID-3.

        assigning_authority:
            Optional authority responsible for assigning
            the patient identifier.

        first_name:
            Optional patient given name.

        last_name:
            Optional patient family name.

        date_of_birth:
            Optional date represented as a Python date.

        sex:
            Optional administrative sex value.

            Permitted values:
                M - Male
                F - Female
                O - Other
                U - Unknown

    Validation:
        patient_id must contain at least one character.

        date_of_birth must be a valid date when supplied.

        sex must match one of the permitted values.

        Unexpected fields are rejected.

    Notes:
        Patient identity matching is performed by the
        repository using patient_id and assigning_authority.

        This schema does not independently verify identity.
    """

    model_config = ConfigDict(extra="forbid")

    patient_id: str = Field(min_length=1)
    assigning_authority: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    date_of_birth: date | None = None
    sex: Literal["M", "F", "O", "U"] | None = None


# ---------------------------------------------------------
# Processing Metadata
# ---------------------------------------------------------

class ProcessingMetadata(BaseModel):
    """
    Represent clinical message processing information.

    Attributes:
        processed_at:
            Date and time when the middleware processed
            the clinical message.

        transformation_version:
            Version of the data transformation logic.

    Validation:
        processed_at must be a valid datetime.

        transformation_version must contain at least
        one character.

        Unexpected fields are rejected.

    Notes:
        The timestamp is supplied by the middleware.

        This schema does not independently require
        the datetime to include timezone information.
    """

    model_config = ConfigDict(extra="forbid")

    processed_at: datetime
    transformation_version: str = Field(min_length=1)


# ---------------------------------------------------------
# Clinical Order Information
# ---------------------------------------------------------

class OrderRecord(BaseModel):
    """
    Represent a normalized clinical order from ORM^O01.

    Attributes:
        order_id:
            Required clinical order identifier.

        order_control:
            Required order control code.

            Example:
                NW - New Order

        order_status:
            Optional order status.

            Example:
                IP - In Process

        procedure_code:
            Required laboratory procedure identifier.

        procedure_name:
            Optional human-readable procedure description.

        coding_system:
            Optional coding system identifier.

            Example:
                LN - LOINC

    Validation:
        order_id, order_control, and procedure_code
        must contain at least one character.

        Unexpected fields are rejected.

    Notes:
        This model validates the structure of an order.

        It does not verify that the order exists in a
        separate clinical order database.

        Order information is currently stored within
        the clinical message's normalized JSONB data.
    """

    model_config = ConfigDict(extra="forbid")

    order_id: str = Field(min_length=1)
    order_control: str = Field(min_length=1)
    order_status: str | None = None
    procedure_code: str = Field(min_length=1)
    procedure_name: str | None = None
    coding_system: str | None = None


# ---------------------------------------------------------
# Laboratory Observation Information
# ---------------------------------------------------------

class ObservationRecord(BaseModel):
    """
    Represent a normalized laboratory observation from ORU^R01.

    Attributes:
        order_id:
            Required identifier of the associated order.

        observation_code:
            Required observation identifier.

        observation_name:
            Optional observation description.

        coding_system:
            Optional observation coding system.

        value_type:
            Required HL7 observation value type.

            Example:
                NM - Numeric

        value:
            Required observation result value.

        units:
            Optional measurement units.

        reference_range:
            Optional reference interval represented as text.

        abnormal_flag:
            Optional abnormal-result indicator.

            Common values:
                N - Normal
                H - High
                L - Low

        result_status:
            Required observation result status.

            Example:
                F - Final

    Validation:
        order_id, observation_code, value_type, value,
        and result_status must contain at least one character.

        Unexpected fields are rejected.

    Notes:
        Observation values remain strings.

        This schema does not perform numeric conversion,
        clinical interpretation, or reference-range validation.

        The order_id is not validated against an existing
        relational clinical order record.

        Laboratory observations are currently stored
        within the normalized JSONB data.
    """

    model_config = ConfigDict(extra="forbid")

    order_id: str = Field(min_length=1)
    observation_code: str = Field(min_length=1)
    observation_name: str | None = None
    coding_system: str | None = None
    value_type: str = Field(min_length=1)
    value: str = Field(min_length=1)
    units: str | None = None
    reference_range: str | None = None
    abnormal_flag: str | None = None
    result_status: str = Field(min_length=1)


# ---------------------------------------------------------
# Complete Clinical Record
# ---------------------------------------------------------

class ClinicalRecord(BaseModel):
    """
    Represent a complete normalized clinical message.

    This is the primary request schema used by the
    Research Backend's clinical ingestion endpoint.

    Attributes:
        source:
            Required HL7 source and message metadata.

        patient:
            Required patient identification and demographics.

        metadata:
            Required processing information.

        raw_message:
            Required original HL7 message content.

        order:
            Optional clinical order information.

        observation:
            Optional laboratory observation information.

    Supported structures:
        ADT^A01:
            Common fields and patient demographics.

        ORM^O01:
            Common fields and optional order information.

        ORU^R01:
            Common fields and optional observation information.

    Validation:
        All common fields are required.

        raw_message must contain at least one character.

        Order and observation objects are optional.

        Unexpected fields are rejected.

    Notes:
        This model validates field types and basic constraints.

        It does not enforce message-specific requirements,
        such as requiring an order object for every ORM
        message or an observation object for every ORU message.

        Message-type validation is performed separately
        by the HL7 Middleware.

        The repository serializes this model into a
        JSON-compatible dictionary for PostgreSQL storage.
    """

    model_config = ConfigDict(extra="forbid")

    source: SourceInfo
    patient: PatientRecord
    metadata: ProcessingMetadata
    raw_message: str = Field(min_length=1)
    order: OrderRecord | None = None
    observation: ObservationRecord | None = None