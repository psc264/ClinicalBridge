"""
ClinicalBridge Research Database Management
===========================================

This module manages PostgreSQL connectivity and SQLAlchemy
database sessions for the ClinicalBridge Research Backend.

The Research Backend receives normalized clinical records
from the HL7 Middleware and persists them in PostgreSQL.

Primary responsibilities:
    - Initialize the SQLAlchemy database engine.
    - Configure PostgreSQL connection pooling.
    - Provide the declarative base for ORM models.
    - Create database sessions.
    - Manage session lifecycles through FastAPI dependencies.

Database configuration is provided by DatabaseSettings,
which reads PostgreSQL connection parameters from
environment variables.

Architecture:
    HL7 Middleware
        -> Research Backend
        -> SQLAlchemy
        -> PostgreSQL

This module does not:
    - Parse HL7 messages.
    - Validate clinical message contents.
    - Define API endpoints.
    - Apply database migrations.

Database schema migrations are managed separately
using Alembic.
"""

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from clinicalbridge_research.config import DatabaseSettings


# ---------------------------------------------------------
# SQLAlchemy Declarative Base
# ---------------------------------------------------------

class Base(DeclarativeBase):
    """
    Base class for SQLAlchemy ORM models.

    All ClinicalBridge database models inherit from this
    class to participate in SQLAlchemy's declarative mapping.

    The base maintains metadata describing database tables,
    columns, constraints, and relationships.

    This metadata can also be referenced by Alembic
    when generating database migrations.
    """

    pass


# ---------------------------------------------------------
# Database Engine Configuration
# ---------------------------------------------------------

def create_database_engine() -> Engine:
    """
    Create and configure the PostgreSQL database engine.

    Returns:
        Engine:
            Configured SQLAlchemy Engine instance.

    Configuration:
        pool_pre_ping=True:
            Checks connections before they are reused
            from the connection pool.

        pool_size=5:
            Maintains a pool configured for five
            persistent database connections.

        max_overflow=10:
            Allows up to ten additional connections
            beyond the configured pool size.

        echo=False:
            Disables automatic SQL statement logging.

    Processing sequence:
        1. Load PostgreSQL settings.
        2. Construct the database connection URL.
        3. Initialize the SQLAlchemy engine.
        4. Configure connection pooling.

    Notes:
        Creating an engine does not immediately establish
        every connection in the pool.

        Connections are generally acquired when database
        operations require them.

        Database credentials must not be logged.
    """

    # Load PostgreSQL configuration from environment variables.
    settings = DatabaseSettings()

    # Initialize the SQLAlchemy engine.
    return create_engine(
        settings.database_url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
        echo=False,
    )


# ---------------------------------------------------------
# Shared Database Engine
# ---------------------------------------------------------

# Create the database engine when this module is imported.
#
# Application sessions share this engine and its
# configured connection pool.

engine = create_database_engine()


# ---------------------------------------------------------
# SQLAlchemy Session Factory
# ---------------------------------------------------------

# SessionLocal creates database sessions bound to
# the shared SQLAlchemy engine.
#
# autoflush=False:
#     Prevents automatic flushing before queries.
#
# expire_on_commit=False:
#     Keeps loaded ORM attributes available after commit,
#     rather than automatically expiring their state.

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
)


# ---------------------------------------------------------
# FastAPI Database Dependency
# ---------------------------------------------------------

def get_db() -> Iterator[Session]:
    """
    Provide a database session to a FastAPI endpoint.

    Yields:
        Session:
            SQLAlchemy session bound to the configured engine.

    Lifecycle:
        1. Create a database session.
        2. Yield the session to the calling endpoint.
        3. Close the session when dependency execution ends.

    Example:
        A FastAPI endpoint can declare:

            session: Session = Depends(get_db)

    Notes:
        The context manager ensures that the session
        is closed after use, including when exceptions occur.

        Transaction commits are not performed automatically
        by this dependency.

        Repository methods are responsible for committing
        transactions when appropriate.

        Closing a session releases its database resources
        and returns eligible connections to the pool.
    """

    # Open a database session for the current operation.
    with SessionLocal() as session:

        # Make the session available to the endpoint.
        yield session

    # The context manager closes the session automatically.
