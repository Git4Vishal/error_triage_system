"""PostgreSQL + pgvector setup for runbook storage"""
import logging
import os

from sqlalchemy import create_engine, text

logger = logging.getLogger(__name__)


def get_connection_string() -> str:
    """Build PostgreSQL connection string from environment"""

    host = os.getenv("DB_HOST", "localhost")
    port = os.getenv("DB_PORT", "5432")
    database = os.getenv("DB_NAME", "ml_platform")
    user = os.getenv("DB_USER", "postgres")
    password = os.getenv("DB_PASSWORD", "StrongPassword123!")

    return f"postgresql://{user}:{password}@{host}:{port}/{database}"


def create_database_if_not_exists():
    """Create database if it doesn't exist"""

    # Connect to default 'postgres' database to check/create
    default_conn_string = get_connection_string().rsplit('/', 1)[0] + '/postgres'

    try:
        engine = create_engine(default_conn_string, isolation_level="AUTOCOMMIT")

        with engine.connect() as conn:
            # Check if database exists
            db_name = os.getenv("DB_NAME", "ml_platform")
            result = conn.execute(text(
                f"SELECT 1 FROM pg_database WHERE datname = '{db_name}'"
            ))

            if not result.fetchone():
                logger.info(f"Creating database {db_name}")
                conn.execute(text(f"CREATE DATABASE {db_name}"))
            else:
                logger.info(f"Database {db_name} already exists")

        engine.dispose()

    except Exception as e:
        logger.error(f"Error creating database: {e}")
        logger.info("Proceeding anyway - database may already exist")


def setup_pgvector_extension():
    """Enable pgvector extension in PostgreSQL"""

    try:
        engine = create_engine(get_connection_string())

        with engine.connect() as conn:
            # Check if extension exists
            result = conn.execute(text(
                "SELECT 1 FROM pg_extension WHERE extname = 'vector'"
            ))

            if not result.fetchone():
                logger.info("Installing pgvector extension")
                conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
                conn.commit()
            else:
                logger.info("pgvector extension already installed")

        engine.dispose()
        return True

    except Exception as e:
        logger.error(f"Error setting up pgvector: {e}")
        logger.error("Please ensure PostgreSQL has pgvector installed")
        logger.error("Run: CREATE EXTENSION vector; in your database")
        return False


def create_runbook_tables():
    """Create tables for runbook storage"""

    try:
        engine = create_engine(get_connection_string())

        # LangChain's PGVector creates its own tables
        # But we can create additional metadata tables

        with engine.connect() as conn:
            # Create runbook metadata table
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS runbook_metadata (
                    id SERIAL PRIMARY KEY,
                    issue_category VARCHAR(100),
                    issue_title TEXT,
                    symptoms TEXT[],
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    usage_count INTEGER DEFAULT 0,
                    success_rate FLOAT DEFAULT 0.0
                )
            """))
            conn.commit()

            logger.info("Created runbook metadata table")

        engine.dispose()
        return True

    except Exception as e:
        logger.error(f"Error creating tables: {e}")
        return False


def verify_connection() -> bool:
    """Verify database connection"""

    try:
        engine = create_engine(get_connection_string())

        with engine.connect() as conn:
            result = conn.execute(text("SELECT version()"))
            version = result.fetchone()[0]
            logger.info(f"Connected to PostgreSQL: {version}")

        engine.dispose()
        return True

    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        return False


def setup_vectorstore():
    """
    Complete vector store setup.

    Steps:
    1. Create database if needed
    2. Enable pgvector extension
    3. Create tables
    4. Verify connection
    """

    logger.info("Starting vector store setup...")

    # Step 1: Create database
    create_database_if_not_exists()

    # Step 2: Verify connection
    if not verify_connection():
        logger.error("Cannot connect to database")
        return False

    # Step 3: Setup pgvector
    if not setup_pgvector_extension():
        logger.error("Failed to setup pgvector extension")
        return False

    # Step 4: Create tables
    if not create_runbook_tables():
        logger.error("Failed to create tables")
        return False

    logger.info("Vector store setup complete!")
    return True


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    setup_vectorstore()
