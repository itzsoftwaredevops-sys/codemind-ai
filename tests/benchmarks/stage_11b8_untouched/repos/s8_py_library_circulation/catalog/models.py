"""SQLAlchemy ORM models for library circulation."""

from sqlalchemy import Column, Date, ForeignKey, Integer, String
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class Book(Base):
    __tablename__ = "books"
    id = Column(Integer, primary_key=True)
    isbn = Column(String(20), nullable=False, unique=True)
    title = Column(String(200), nullable=False)


class Loan(Base):
    __tablename__ = "loans"
    id = Column(Integer, primary_key=True)
    book_id = Column(Integer, ForeignKey("books.id"), nullable=False)
    patron_card = Column(String(32), nullable=False)
    due_date = Column(Date, nullable=False)


class HoldRequest(Base):
    __tablename__ = "hold_requests"
    id = Column(Integer, primary_key=True)
    book_id = Column(Integer, nullable=False)
    queue_position = Column(Integer, nullable=False)
