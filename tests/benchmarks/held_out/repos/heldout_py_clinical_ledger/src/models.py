"""SQLAlchemy ORM models for the clinical ledger."""

from sqlalchemy import Column, ForeignKey, Integer, String
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class Patient(Base):
    __tablename__ = "patients"
    id = Column(Integer, primary_key=True)
    mrn = Column(String(32), nullable=False, unique=True)
    ward_code = Column(String(16), nullable=False)


class LabResult(Base):
    __tablename__ = "lab_results"
    id = Column(Integer, primary_key=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    biomarker = Column(String(64), nullable=False)
    reading = Column(String(32), nullable=False)


class SpecimenNote(Base):
    __tablename__ = "specimen_notes"
    id = Column(Integer, primary_key=True)
    # Intentionally no declared ForeignKey — tests heuristic inferred relation
    patient_id = Column(Integer, nullable=False)
    note_text = Column(String(256), nullable=False)
