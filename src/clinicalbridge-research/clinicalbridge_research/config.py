"""
ClinicalBridge Research Backend Configuration
=============================================

This module manages database configuration for the
ClinicalBridge Research Backend.

The Research Backend receives normalized clinical records
from the HL7 Middleware and persists them in PostgreSQL.

Supported clinical message types:
    ADT^A01 - Patient admissions
    ORM^O01 - Clinical laboratory orders
    ORU^R01 - Laboratory observation results

Primary responsibilities:
    - Load PostgreSQL configuration from environment variables.
    - Provide default database connection settings.
    - Validate database port and password requirements.
    - Construct a SQLAlchemy-compatible database URL.

Configuration is managed using Pydantic Settings.

Environment variables:
    POSTGRES_HOST
    POSTGRES_PORT
    POSTGRES_DB
    POSTGRES_USER
    POSTGRES_PASSWORD

Local development defaults:
    Host: 127.0.0.1
    Port: 5432
    Database: clinicalbridge
    User: clinicalbridge

Docker Compose configuration:
    Host: postgres
    Port: 5432

The database password must be supplied through configuration.

Security:
    Database credentials should not be hardcoded into
    application source code.

    Database connection URLs containing credentials
    should not be written to application logs.

All clinical data used in this demonstration is synthetic.
"""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    """
    Define and validate PostgreSQL connection settings.

    DatabaseSettings loads configuration from environment
    variables prefixed with POSTGRES_.

    Pydantic Settings automatically maps environment variables
    to the corresponding model fields.

    Attributes:
        host:
            PostgreSQL server hostname or IP address.

        port:
            PostgreSQL TCP port.
            Must be between 1 and 65535.

        db:
            Name of the PostgreSQL database.

        user:
            PostgreSQL authentication username.

        password:
            PostgreSQL authentication password.
            Must contain at least one character.

    Notes:
        Default values support local development.

        Docker Compose overrides the hostname so the
        Research Backend can connect to the PostgreSQL
        container using its service name.

        Unknown configuration fields are ignored.
    """

    # ---------------------------------------------------------
    # Pydantic Settings Configuration
    # ---------------------------------------------------------

    # Environment variables use the POSTGRES_ prefix.
    #
    # Example:
    #     POSTGRES_HOST maps to host.
    #     POSTGRES_PASSWORD maps to password.
    #
    # extra="ignore" allows unrelated configuration values
    # to be ignored during settings validation.

    model_config = SettingsConfigDict(
        env_prefix="POSTGRES_",
        extra="ignore",
    )

    # ---------------------------------------------------------
    # PostgreSQL Connection Settings
    # ---------------------------------------------------------

    # Database server address.
    # Defaults to the local loopback interface.
    host: str = "127.0.0.1"

    # Database TCP port.
    # Validation prevents values outside the valid port range.
    port: int = Field(
        default=5432,
        ge=1,
        le=65535,
    )

    # Database name.
    db: str = "clinicalbridge"

    # Database authentication username.
    user: str = "clinicalbridge"

    # Required database password.
    #
    # No default is supplied to prevent the application
    # from silently using a hardcoded password.
    password: str = Field(min_length=1)

    # ---------------------------------------------------------
    # SQLAlchemy Database URL
    # ---------------------------------------------------------

    @property
    def database_url(self) -> str:
        """
        Construct the PostgreSQL connection URL.

        Returns:
            str:
                A SQLAlchemy-compatible connection URL
                using the PostgreSQL psycopg driver.

        Connection components:
            Driver: postgresql+psycopg
            Username: Configured PostgreSQL user
            Password: Configured PostgreSQL password
            Host: Configured PostgreSQL server
            Port: Configured PostgreSQL port
            Database: Configured PostgreSQL database

        Notes:
            SQLAlchemy URL.create() handles the construction
            of the database connection URL.

            render_as_string(hide_password=False) includes
            the actual password in the returned string.

            This is required by the current database
            connection configuration.

            Do not print, log, or expose this property
            through an API response.

            The property constructs a URL but does not
            establish a database connection.
        """

        # Import SQLAlchemy's URL builder.
        from sqlalchemy.engine import URL

        # Construct the database URL using the configured
        # PostgreSQL connection parameters.
        return URL.create(
            drivername="postgresql+psycopg",
            username=self.user,
            password=self.password,
            host=self.host,
            port=self.port,
            database=self.db,
        ).render_as_string(hide_password=False)