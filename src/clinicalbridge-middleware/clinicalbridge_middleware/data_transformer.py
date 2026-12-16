"""
ClinicalBridge HL7 Data Transformer
===================================

This module transforms parsed HL7 v2.5.1 messages into a normalized
JSON-compatible structure for ingestion by the ClinicalBridge
Research Backend.

Supported message types:
    ADT^A01 - Patient admission
    ORM^O01 - Clinical laboratory order
    ORU^R01 - Laboratory observation/result

Responsibilities:
    - Validate the presence of required patient information.
    - Normalize patient demographics.
    - Convert HL7 date formats into ISO 8601.
    - Preserve message source and processing metadata.
    - Extract clinical order information when available.
    - Extract laboratory observation data when available.
    - Preserve the original HL7 message for traceability.

The resulting dictionary is transmitted to the Research Backend
through its REST API and persisted in PostgreSQL.

All clinical information in the demonstration environment is
synthetically generated.
"""

from clinicalbridge_middleware.hl7_parser import ParsedHl7Message
from datetime import datetime, timezone
from typing import Any


class DataTransformer:
    """
    This class provides a common transformation interface for
    supported HL7 message types.

    Patient demographics, source information, processing metadata,
    and the original HL7 message are included in every transformed
    record.

    Optional order and observation information is included when
    present in the parsed message.

    The transformer does not communicate directly with the database.
    Persistence is handled by the Research Backend.
    """

    def transform(self, message: ParsedHl7Message) -> dict[str, Any]:
        """
        Transform a parsed HL7 message into a normalized dictionary.

        Args:
            message:
                ParsedHl7Message containing the extracted HL7 header,
                patient demographics, raw message, and optional
                order or observation information.

        Returns:
            dict[str, Any]:
                A JSON-compatible dictionary containing:

                source:
                    Sending system, facility, message type,
                    control ID, and HL7 version.

                patient:
                    Patient identifier, assigning authority,
                    demographics, and normalized date of birth.

                metadata:
                    Processing timestamp and transformation version.

                raw_message:
                    Original HL7 message content.

                order:
                    Optional clinical order information for ORM
                    messages.

                observation:
                    Optional laboratory result information for ORU
                    messages.

        Raises:
            ValueError:
                If patient information is missing, the patient
                identifier is empty, or the date of birth is invalid.

        Notes:
            The transformer does not modify the original HL7 message.

            Optional order and observation sections are included
            only when they exist in the parsed message.
        """

        # ---------------------------------------------------------
        # Validate required patient information
        # ---------------------------------------------------------

        if message.patient is None:
            raise ValueError("HL7 message contains no patient data")

        patient = message.patient
        patient_id = patient.get("patient_id")

        if not patient_id:
            raise ValueError("Patient identifier is required")

        # Convert HL7 YYYYMMDD date into ISO 8601 YYYY-MM-DD.
        date_of_birth = self._parse_date(patient.get("date_of_birth"))

        # ---------------------------------------------------------
        # Build the common normalized clinical record
        # ---------------------------------------------------------

        normalized_data = {
            "source": {
                "system": message.sending_application,
                "facility": message.sending_facility,
                "message_type": message.message_type,
                "trigger_event": message.trigger_event,
                "message_control_id": message.control_id,
                "hl7_version": message.version,
            },
            "patient": {
                "patient_id": patient_id,
                "assigning_authority": patient.get("assigning_authority"),
                "first_name": patient.get("first_name"),
                "last_name": patient.get("last_name"),
                "date_of_birth": date_of_birth,
                "sex": patient.get("sex"),
            },
            "metadata": {
                "processed_at": datetime.now(timezone.utc).isoformat(),
                "transformation_version": "1.0",
            },

            # Preserve the original message for inspection,
            # troubleshooting, and traceability.
            "raw_message": message.raw_message,
        }

        # ---------------------------------------------------------
        # ORM: Normalize clinical order information
        # ---------------------------------------------------------

        # Include order details when the parser extracted
        # an ORC/OBR order structure.

        if message.order is not None:
            normalized_data["order"] = {
                "order_id": message.order["order_id"],
                "order_control": message.order["order_control"],
                "order_status": message.order["order_status"],
                "procedure_code": message.order["procedure_code"],
                "procedure_name": message.order["procedure_name"],
                "coding_system": message.order["coding_system"],
            }

        # ---------------------------------------------------------
        # ORU: Normalize laboratory observation information
        # ---------------------------------------------------------

        # Include laboratory results when the parser extracted
        # an OBX observation structure.

        if message.observation is not None:
            normalized_data["observation"] = {
                "order_id": message.observation["order_id"],
                "observation_code": message.observation["observation_code"],
                "observation_name": message.observation["observation_name"],
                "coding_system": message.observation["coding_system"],
                "value_type": message.observation["value_type"],
                "value": message.observation["value"],
                "units": message.observation["units"],
                "reference_range": message.observation["reference_range"],
                "abnormal_flag": message.observation["abnormal_flag"],
                "result_status": message.observation["result_status"],
            }
        
        # Return the normalized record to the message handler,
        # which forwards it to the Research Backend.
        return normalized_data

    @staticmethod
    def _parse_date(value: str | None) -> str | None:
        """
        Convert an HL7 date into ISO 8601 format.

        HL7 date format:
            YYYYMMDD

        Output format:
            YYYY-MM-DD

        Args:
            value:
                HL7 date string or None.

        Returns:
            str | None:
                ISO-formatted date, or None when no date is provided.

        Raises:
            ValueError:
                If the supplied date cannot be parsed.

        Example:
            Input:  "19850626"
            Output: "1985-06-26"
        """
        
        if not value:
            return None

        try:
            parsed = datetime.strptime(value, "%Y%m%d")
            return parsed.date().isoformat()
        except ValueError as exc:
            raise ValueError(f"Invalid HL7 date of birth: {value}") from exc