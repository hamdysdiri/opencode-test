"""
Database connection and session management
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, scoped_session
from config import Config

# Create engine
engine = create_engine(
    Config.SQLALCHEMY_DATABASE_URI,
    connect_args={"check_same_thread": False}  # SQLite specific
)

# Create session factory
session_factory = sessionmaker(bind=engine)
Session = scoped_session(session_factory)

# Base class for models
Base = declarative_base()


def init_db():
    """Initialize database - creates all tables"""
    from models import User, Pizza, Order, OrderItem
    Base.metadata.create_all(engine)


def get_session():
    """Get a new database session"""
    return Session()


def close_session():
    """Remove the current session"""
    Session.remove()
