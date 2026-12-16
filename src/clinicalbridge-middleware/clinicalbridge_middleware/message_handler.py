"""
ClinicalBridge HL7 Message Handler
==================================

This module coordinates the processing of incoming HL7 v2.5.1
messages received by the ClinicalBridge MLLP integration server.

Supported message types:
    ADT^A01 - Patient admission
    ORM^O01 - Clinical laboratory order
    ORU^R01 - Laboratory observation/result

Primary responsibilities:
    - Parse incoming HL7 messages.
    - Validate required message headers and segments.
    - Identify supported HL7 message types.
    - Transform accepted messages into normalized JSON.
    - Forward normalized records to the Research Backend.
    - Generate HL7 application acknowledgments.

Clinical data flow:
    EHR Simulator
        -> MLLP Server
        -> HL7 Message Handler
        -> HL7 Parser
        -> Data Transformer
        -> Research Backend
        -> PostgreSQL

Acknowledgment flow:
    Research Backend
        -> HL7 Message Handler
        -> MLLP Server
        -> EHR Simulator

The handler returns an HL7 acknowledgment after successful
processing or rejection of a message.

Unsupported message types receive an AR acknowledgment.

Parsing, transformation, or Research Backend failures may
raise exceptions to the MLLP server rather than producing
an HL7 acknowledgment.

All clinical data used by this demonstration is synthetic.
"""

import logging
from datetime import datetime, timezone
from uuid import uuid4

from clinicalbridge_middleware.data_transformer import DataTransformer
from clinicalbridge_middleware.hl7_parser import Hl7Parser
from clinicalbridge_middleware.research_client import ResearchClient


# ---------------------------------------------------------
# Module Logging
# ---------------------------------------------------------

logger = logging.getLogger(__name__)


class Hl7MessageHandler:
    """
    Coordinate HL7 message processing and acknowledgment generation.

    This class connects three middleware components:

        Hl7Parser:
            Extracts structured information from HL7 messages.

        DataTransformer:
            Converts parsed messages into normalized dictionaries.

        ResearchClient:
            Sends normalized clinical records to the Research
            Backend through its REST API.

    The handler validates supported message types and required
    segments before forwarding clinical data.

    Successful ingestion results in an AA acknowledgment.
    Unsupported messages result in an AR acknowledgment.

    The handler does not write directly to PostgreSQL.
    """

    def __init__(self) -> None:
        """
        Initialize the HL7 message-processing components.

        Creates instances of the parser, transformer, and
        Research Backend API client.
        """

        self._parser = Hl7Parser()
        self._transformer = DataTransformer()
        self._research_client = ResearchClient()

    async def handle(self, message: str) -> str:
        """
        Process an incoming HL7 message and generate an acknowledgment.

        Args:
            message:
                Raw HL7 v2.5.1 message received through MLLP.

        Returns:
            str:
                HL7 acknowledgment containing:

                MSH:
                    Acknowledgment message header.

                MSA:
                    Message acknowledgment status and original
                    message control identifier.

        Raises:
            ValueError:
                If the HL7 message header is missing,
                incomplete, or lacks a message control ID.

            Exception:
                Parser, transformation, or Research Backend
                errors may propagate to the MLLP server.

        Processing sequence:
            1. Parse the incoming HL7 message.
            2. Extract and validate the message header.
            3. Identify required segments.
            4. Determine whether the message type is supported.
            5. Transform accepted messages into normalized JSON.
            6. Send normalized data to the Research Backend.
            7. Generate an HL7 acknowledgment.

        Notes:
            AA indicates that a supported message was processed
            and the Research Backend ingestion call completed.

            AR indicates that the message was rejected because
            its type or required segments were unsupported.

            This implementation does not generate an HL7 error
            acknowledgment for every possible processing failure.
        """

        # ---------------------------------------------------------
        # Parse the incoming HL7 message
        # ---------------------------------------------------------

        parsed = self._parser.parse(message)

        logger.info(
            "Parsed HL7: type=%s^%s patient=%s",
            parsed.message_type,
            parsed.trigger_event,
            parsed.patient,
        )

        # ---------------------------------------------------------
        # Extract individual HL7 segments
        # ---------------------------------------------------------

        # HL7 segments are separated by carriage returns.
        # Remove trailing carriage returns and empty segments.

        segments = [
            segment
            for segment in message.strip("\r").split("\r")
            if segment
        ]

        # ---------------------------------------------------------
        # Validate the MSH message header
        # ---------------------------------------------------------

        # Every supported HL7 message must begin with MSH.

        if not segments or not segments[0].startswith("MSH|"):
            raise ValueError("Missing HL7 MSH segment")

        msh = segments[0].split("|")

        if len(msh) < 12:
            raise ValueError("Incomplete HL7 message header")

        # Extract the fields needed for validation and
        # acknowledgment generation.
        #
        # MSH-9:  Message type and trigger event
        # MSH-10: Message control ID
        # MSH-11: Processing ID
        # MSH-12: HL7 version

        message_type = msh[8]
        control_id = msh[9]
        processing_id = msh[10]
        version = msh[11]

        if not control_id:
            raise ValueError("Missing message control ID")

        # ---------------------------------------------------------
        # Identify segments present in the message
        # ---------------------------------------------------------

        # A set allows efficient checks for required segments.

        segment_types = {
            segment.split("|", 1)[0]
            for segment in segments
        }

        # ---------------------------------------------------------
        # Validate ADT^A01 patient admission messages
        # ---------------------------------------------------------

        # Required segments:
        #     EVN - Event information
        #     PID - Patient identification
        #     PV1 - Patient visit

        is_adt = (
            parsed.message_type == "ADT"
            and parsed.trigger_event == "A01"
            and {"EVN", "PID", "PV1"}.issubset(segment_types)
        )

        # ---------------------------------------------------------
        # Validate ORM^O01 clinical order messages
        # ---------------------------------------------------------

        # Required segments:
        #     PID - Patient identification
        #     ORC - Order control
        #     OBR - Observation request

        is_orm = (
            parsed.message_type == "ORM"
            and parsed.trigger_event == "O01"
            and {"PID", "ORC", "OBR"}.issubset(segment_types)
        )

        # ---------------------------------------------------------
        # Validate ORU^R01 laboratory result messages
        # ---------------------------------------------------------

        # Required segments:
        #     PID - Patient identification
        #     OBR - Observation request
        #     OBX - Observation result
        #
        # The parser must also have extracted an observation.

        is_oru = (
            parsed.message_type == "ORU"
            and parsed.trigger_event == "R01"
            and {"PID", "OBR", "OBX"}.issubset(segment_types)
            and parsed.observation is not None
        )

        # ---------------------------------------------------------
        # Determine message acceptance
        # ---------------------------------------------------------

        # A message is accepted when it matches one of the
        # supported message types and required segment checks.

        accepted = is_adt or is_orm or is_oru

        acknowledgment_code = "AA" if accepted else "AR"

        # ---------------------------------------------------------
        # Transform and forward accepted messages
        # ---------------------------------------------------------

        if accepted:

            # Convert parsed HL7 information into the normalized
            # clinical record expected by the Research Backend.
            normalized_data = self._transformer.transform(parsed)

            # Submit the normalized record to the Research Backend.
            #
            # The Research Backend performs additional validation
            # and manages PostgreSQL persistence.
            result = await self._research_client.send_clinical_record(
                normalized_data
            )

            logger.info(
                "Normalized clinical data: "
                "control_id=%s patient_id=%s "
                "transformation_version=%s",
                normalized_data["source"]["message_control_id"],
                normalized_data["patient"]["patient_id"],
                normalized_data["metadata"]["transformation_version"],
            )

            logger.info(
                "Research ingestion response: %s",
                result,
            )

        # ---------------------------------------------------------
        # Log message-processing outcome
        # ---------------------------------------------------------

        logger.info(
            "HL7 message received: type=%s control_id=%s accepted=%s",
            message_type,
            control_id,
            accepted,
        )

        # ---------------------------------------------------------
        # Generate acknowledgment metadata
        # ---------------------------------------------------------

        # Generate a UTC timestamp for the acknowledgment MSH.

        timestamp = datetime.now(
            timezone.utc
        ).strftime("%Y%m%d%H%M%S")

        # Each acknowledgment receives its own unique control ID.

        ack_control_id = uuid4().hex

        # Extract the original trigger event.
        #
        # Examples:
        #     ADT^A01 -> A01
        #     ORM^O01 -> O01
        #     ORU^R01 -> R01

        trigger_event = (
            message_type.split("^")[1]
            if "^" in message_type
            else ""
        )

        # Construct the acknowledgment message type.
        #
        # Examples:
        #     ACK^A01^ACK
        #     ACK^O01^ACK
        #     ACK^R01^ACK

        ack_type = (
            f"ACK^{trigger_event}^ACK"
            if trigger_event
            else "ACK"
        )

        # ---------------------------------------------------------
        # Build the acknowledgment MSH segment
        # ---------------------------------------------------------

        # Swap the original sending and receiving applications
        # and facilities so the acknowledgment is addressed
        # back to the original sender.

        ack_msh = (
            f"MSH|^~\\&|{msh[4]}|{msh[5]}|"
            f"{msh[2]}|{msh[3]}|{timestamp}||"
            f"{ack_type}|{ack_control_id}|"
            f"{processing_id}|{version}"
        )

        # ---------------------------------------------------------
        # Build the acknowledgment MSA segment
        # ---------------------------------------------------------

        # MSA-1 contains the acknowledgment code:
        #     AA - Application Accept
        #     AR - Application Reject
        #
        # MSA-2 references the original message control ID.

        ack_msa = f"MSA|{acknowledgment_code}|{control_id}"

        # ---------------------------------------------------------
        # Return the completed HL7 acknowledgment
        # ---------------------------------------------------------

        return f"{ack_msh}\r{ack_msa}\r"