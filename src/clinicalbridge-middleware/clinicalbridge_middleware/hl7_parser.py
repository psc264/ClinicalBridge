"""
ClinicalBridge HL7 Message Parser
=================================

This module parses HL7 v2.5.1 messages received by the
ClinicalBridge integration middleware.

The parser uses hl7apy to interpret HL7 message structures
and extract clinical information into Python dictionaries.

Supported message types:
    ADT^A01 - Patient admission
    ORM^O01 - Clinical laboratory order
    ORU^R01 - Laboratory observation/result

Responsibilities:
    - Validate that an HL7 message is not empty.
    - Extract message header information.
    - Identify the HL7 message type and trigger event.
    - Extract patient demographics from PID segments.
    - Extract clinical order information from ORC and OBR.
    - Extract laboratory observations from OBR and OBX.
    - Preserve the original HL7 message.

The parsed information is passed to DataTransformer for
normalization before ingestion by the Research Backend.

This implementation extracts one order or observation per
message. Support for repeating order and observation groups
may be added in future versions.
"""

from dataclasses import dataclass
from hl7apy.parser import parse_message
from typing import Any


@dataclass(frozen=True)
class ParsedHl7Message:
    """
    Represent the information extracted from an HL7 message.

    Attributes:
        message_type:
            HL7 message category, such as ADT, ORM, or ORU.

        trigger_event:
            HL7 event identifier, such as A01, O01, or R01.

        control_id:
            Unique message control identifier from MSH-10.

        version:
            HL7 version specified in MSH-12.

        sending_application:
            Sending application identifier from MSH-3.

        sending_facility:
            Sending facility identifier from MSH-4.

        patient:
            Patient demographics extracted from PID.
            None when no PID segment exists.

        raw_message:
            Original HL7 message content.

        order:
            Optional clinical order information extracted
            from ORC and OBR for ORM^O01 messages.

        observation:
            Optional laboratory observation information
            extracted from OBR and OBX for ORU^R01 messages.

    Notes:
        The dataclass is frozen to prevent reassignment of
        its fields after creation.

        Nested dictionaries remain mutable.
    """

    message_type: str
    trigger_event: str
    control_id: str
    version: str
    sending_application: str
    sending_facility: str
    patient: dict[str, Any] | None
    raw_message: str
    order: dict[str, Any] | None = None
    observation: dict[str, Any] | None = None


class Hl7Parser:
    """
    Parse incoming HL7 messages into structured clinical data.

    The parser extracts common message metadata and patient
    information for supported HL7 message types.

    Message-specific parsing is performed for:

        ORM^O01:
            Clinical orders using ORC and OBR segments.

        ORU^R01:
            Laboratory observations using OBR and OBX segments.

    This class is responsible for extracting information,
    not transforming or persisting clinical records.

    Validation of required message segments and message
    acceptance is handled separately by Hl7MessageHandler.
    """

    def parse(self, raw_message: str) -> ParsedHl7Message:
        """
        Parse an HL7 message into a ParsedHl7Message object.

        Args:
            raw_message:
                Original HL7 message containing segments
                separated by carriage returns.

        Returns:
            ParsedHl7Message:
                Structured message metadata, patient information,
                and optional order or observation details.

        Raises:
            ValueError:
                If the message is empty or does not contain
                a valid message type and trigger event.

            Exception:
                Parsing errors raised by hl7apy may propagate
                when the HL7 message is malformed.

        Notes:
            find_groups=False allows the parser to access
            message segments directly through message.children.

            Message-specific extraction is determined by
            the message type and trigger event in MSH-9.
        """

        # ---------------------------------------------------------
        # Validate incoming message
        # ---------------------------------------------------------

        if not raw_message.strip():
            raise ValueError("HL7 message cannot be empty")

        # Parse the HL7 message without grouping segments.
        message = parse_message(raw_message, find_groups=False,)

        # ---------------------------------------------------------
        # Extract message header information
        # ---------------------------------------------------------

        msh = message.msh

        # MSH-9 identifies the message type and trigger event.
        # Example: ORU^R01^ORU_R01
        message_type = msh.msh_9.value.split("^")

        if len(message_type) < 2:
            raise ValueError("Invalid HL7 message type")

        # ---------------------------------------------------------
        # Extract common patient information
        # ---------------------------------------------------------

        patient = self._parse_patient(message)

        # ---------------------------------------------------------
        # Extract ORM clinical order information
        # ---------------------------------------------------------

        order = (
            self._parse_order(message)
            if message_type[0] == "ORM"
            and message_type[1] == "O01"
            else None
        )

        # ---------------------------------------------------------
        # Extract ORU laboratory observation information
        # ---------------------------------------------------------

        observation = (
            self._parse_observation(message)
            if message_type[0] == "ORU"
            and message_type[1] == "R01"
            else None
        )

        # ---------------------------------------------------------
        # Return the structured HL7 message
        # ---------------------------------------------------------

        return ParsedHl7Message(
            message_type=message_type[0],
            trigger_event=message_type[1],
            control_id=msh.msh_10.value,
            version=msh.msh_12.value,
            sending_application=msh.msh_3.value,
            sending_facility=msh.msh_4.value,
            patient=patient,
            raw_message=raw_message,
            order=order,
            observation=observation,
        )

    def _parse_patient(self, message) -> dict[str, Any] | None:
        """
        Extract patient demographics from the PID segment.

        HL7 fields:
            PID-3: Patient identifier and assigning authority
            PID-5: Patient name
            PID-7: Date of birth
            PID-8: Administrative sex

        Args:
            message:
                Parsed hl7apy message object.

        Returns:
            dict[str, Any] | None:
                Patient demographics or None if PID is absent.

        Notes:
            HL7 composite fields use the caret (^) separator.

            The date of birth is returned in its original
            HL7 format. DataTransformer performs date
            normalization separately.
        """

        # Search for the first PID segment.
        pid_segments = message.children

        pid = next(
            (
                segment
                for segment in pid_segments
                if segment.name == "PID"
            ),
            None,
        )

        if pid is None:
            return None

        # Extract composite patient identifier and name.
        patient_identifier = pid.pid_3.value.split("^")
        patient_name = pid.pid_5.value.split("^")

        return {
            "patient_id": patient_identifier[0],
            "assigning_authority": (
                patient_identifier[3]
                if len(patient_identifier) > 3
                else None
            ),
            "last_name": patient_name[0],
            "first_name": (
                patient_name[1]
                if len(patient_name) > 1
                else None
            ),
            "date_of_birth": pid.pid_7.value,
            "sex": pid.pid_8.value,
        }

    def _parse_order(self, message) -> dict[str, Any] | None:
        """
        Extract clinical order information from ORM messages.

        HL7 fields:
            ORC-1: Order control code
            ORC-2: Placer order number
            ORC-5: Order status
            OBR-4: Requested procedure identifier

        Args:
            message:
                Parsed hl7apy message object.

        Returns:
            dict[str, Any] | None:
                Clinical order information, or None when
                either ORC or OBR is absent.

        Notes:
            This implementation extracts the first ORC
            and first OBR segments.

            Multiple orders within a single HL7 message
            are not currently supported.
        """

        # Locate the first order control segment.
        orc = next(
            (
                segment
                for segment in message.children
                if segment.name == "ORC"
            ),
            None,
        )

        # Locate the first observation request segment.
        obr = next(
            (
                segment
                for segment in message.children
                if segment.name == "OBR"
            ),
            None,
        )

        if orc is None or obr is None:
            return None

        # OBR-4 contains the procedure code, description,
        # and coding system separated by carets.
        procedure = obr.obr_4.value.split("^")

        return {
            "order_id": orc.orc_2.value.split("^")[0],
            "order_control": orc.orc_1.value,
            "order_status": orc.orc_5.value,
            "procedure_code": procedure[0],
            "procedure_name": (
                procedure[1]
                if len(procedure) > 1
                else None
            ),
            "coding_system": (
                procedure[2]
                if len(procedure) > 2
                else None
            ),
        }

    def _parse_observation(self, message) -> dict[str, Any] | None:
        """
        Extract laboratory observation data from ORU messages.

        HL7 fields:
            OBR-2: Placer order number
            OBX-2: Observation value type
            OBX-3: Observation identifier
            OBX-5: Observation value
            OBX-6: Units
            OBX-7: Reference range
            OBX-8: Abnormal flag
            OBX-11: Observation result status

        Args:
            message:
                Parsed hl7apy message object.

        Returns:
            dict[str, Any] | None:
                Laboratory observation information, or None
                when OBR or OBX is absent.

        Notes:
            This implementation extracts the first OBR
            and first OBX segments.

            Multiple observations within a single ORU
            message are not currently supported.

            The observation value remains a string.
            Numeric conversion is not performed here.
        """

        # Locate the observation request segment.
        obr = next(
            (
                segment
                for segment in message.children
                if segment.name == "OBR"
            ),
            None,
        )

        # Locate the first observation result segment.
        obx = next(
            (
                segment
                for segment in message.children
                if segment.name == "OBX"
            ),
            None,
        )

        if obr is None or obx is None:
            return None

        # OBX-3 contains the observation identifier,
        # description, and coding system.
        identifier = obx.obx_3.value.split("^")

        return {
            "order_id": obr.obr_2.value.split("^")[0],
            "observation_code": identifier[0],
            "observation_name": (
                identifier[1]
                if len(identifier) > 1
                else None
            ),
            "coding_system": (
                identifier[2]
                if len(identifier) > 2
                else None
            ),
            "value_type": obx.obx_2.value,
            "value": obx.obx_5.value,
            "units": obx.obx_6.value,
            "reference_range": obx.obx_7.value,
            "abnormal_flag": obx.obx_8.value,
            "result_status": obx.obx_11.value,
        }