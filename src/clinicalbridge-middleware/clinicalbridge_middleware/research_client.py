"""
ClinicalBridge Research API Client
==================================

This module provides asynchronous HTTP communication between
the ClinicalBridge HL7 Middleware and the Research Backend.

The middleware receives HL7 v2.5.1 messages from the simulated
EHR, parses and validates them, and transforms the information
into normalized JSON-compatible clinical records.

ResearchClient forwards those records to the Research Backend
for validation and persistent storage in PostgreSQL.

Supported clinical message types:
    ADT^A01 - Patient admission
    ORM^O01 - Clinical laboratory order
    ORU^R01 - Laboratory observation/result

Primary responsibilities:
    - Configure the Research Backend API address.
    - Establish asynchronous HTTP communication.
    - Submit normalized clinical records as JSON.
    - Enforce an HTTP request timeout.
    - Detect unsuccessful HTTP responses.
    - Return the Research Backend's JSON response.

Clinical data flow:
    EHR Simulator
        -> HL7 Middleware
        -> DataTransformer
        -> ResearchClient
        -> Research Backend
        -> PostgreSQL

This module does not:
    - Parse HL7 messages.
    - Generate HL7 acknowledgments.
    - Validate clinical data independently.
    - Write directly to PostgreSQL.

All clinical data in the demonstration environment
is synthetically generated.
"""

import os
from typing import Any

import httpx


class ResearchClient:
    """
    Provide asynchronous access to the Research Backend API.

    ResearchClient acts as the HTTP integration boundary
    between the HL7 Middleware and the Research Backend.

    It receives normalized clinical records from the message
    handler and submits them to the Research Backend's
    clinical ingestion endpoint.

    The Research Backend performs additional validation
    and manages PostgreSQL persistence.

    HTTP communication is implemented using httpx.
    """

    def __init__(
        self,
        base_url: str | None = None,
    ) -> None:
        """
        Initialize the Research Backend API client.

        Args:
            base_url:
                Optional Research Backend base URL.

                When provided, this value takes precedence
                over the environment variable.

                When omitted, the client reads the
                RESEARCH_API_URL environment variable.

                If neither is supplied, the client uses
                the local development address.

        Configuration:
            Local development:
                http://127.0.0.1:8002

            Docker Compose:
                http://research:8002

        Notes:
            Docker Compose allows containers on the same
            network to communicate using service names.

            The trailing slash is removed to maintain
            consistent endpoint construction.

            This configuration does not automatically
            enable HTTPS. Transport security must be
            configured separately for public deployment.
        """

        # ---------------------------------------------------------
        # Resolve the Research Backend API address
        # ---------------------------------------------------------

        # Configuration precedence:
        #
        # 1. Explicit base_url argument
        # 2. RESEARCH_API_URL environment variable
        # 3. Local development default

        self._base_url = (
            base_url
            or os.getenv(
                "RESEARCH_API_URL",
                "http://127.0.0.1:8002",
            )
        ).rstrip("/")

    async def send_clinical_record(
        self,
        record: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Submit a normalized clinical record to the Research Backend.

        Args:
            record:
                JSON-compatible dictionary containing normalized
                clinical information.

                The record may include:

                source:
                    HL7 message metadata and source identifiers.

                patient:
                    Patient demographics and identifiers.

                metadata:
                    Processing timestamp and transformation version.

                raw_message:
                    Original HL7 message content.

                order:
                    Optional clinical order information.

                observation:
                    Optional laboratory observation information.

        Returns:
            dict[str, Any]:
                JSON response returned by the Research Backend.

                A successful response may contain:
                    - Storage status
                    - HL7 message control identifier
                    - Patient identifier

        Raises:
            httpx.HTTPStatusError:
                If the Research Backend returns an unsuccessful
                HTTP status code.

            httpx.RequestError:
                If a connection, network, or transport error
                occurs.

            httpx.TimeoutException:
                If the HTTP operation exceeds its timeout.

        Processing sequence:
            1. Create an asynchronous HTTP client.
            2. Configure the Research Backend base URL.
            3. Submit the normalized record as JSON.
            4. Check the HTTP response status.
            5. Decode and return the JSON response.

        Notes:
            The HTTP request timeout is 10 seconds.

            The client is automatically closed when the
            asynchronous context manager exits.

            This implementation creates a new HTTP client
            for each ingestion request.

            Automatic retries are not currently implemented.

            Exceptions propagate to the calling message handler,
            which determines how processing failures affect
            the MLLP transaction.
        """

        # ---------------------------------------------------------
        # Create an asynchronous HTTP client
        # ---------------------------------------------------------

        async with httpx.AsyncClient(
            base_url=self._base_url,
            timeout=10.0,
        ) as client:

            # -----------------------------------------------------
            # Submit normalized clinical data
            # -----------------------------------------------------

            # Send the clinical record as a JSON request body
            # to the Research Backend ingestion endpoint.
            response = await client.post(
                "/api/ingestion/clinical",
                json=record,
            )

            # -----------------------------------------------------
            # Validate the HTTP response
            # -----------------------------------------------------

            # Raise an exception for unsuccessful HTTP status
            # codes, such as 400, 422, 500, or 503.
            #
            # The calling message handler is responsible for
            # handling or propagating these exceptions.
            response.raise_for_status()

            # -----------------------------------------------------
            # Return the Research Backend response
            # -----------------------------------------------------

            # Decode the response JSON and return it to the
            # HL7 message handler.
            return response.json()