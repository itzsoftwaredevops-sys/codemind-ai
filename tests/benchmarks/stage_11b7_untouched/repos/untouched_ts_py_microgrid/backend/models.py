"""SQLAlchemy ORM models for the microgrid telemetry backend."""

from sqlalchemy import Column, Float, ForeignKey, Integer, String
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class Substation(Base):
    __tablename__ = "substations"
    id = Column(Integer, primary_key=True)
    code = Column(String(24), nullable=False, unique=True)


class MeterReading(Base):
    __tablename__ = "meter_readings"
    id = Column(Integer, primary_key=True)
    substation_id = Column(Integer, ForeignKey("substations.id"), nullable=False)
    kilowatts = Column(Float, nullable=False)


class FaultLog(Base):
    __tablename__ = "fault_logs"
    id = Column(Integer, primary_key=True)
    # Intentionally omits declared ForeignKey for heuristic inference evaluation
    substation_id = Column(Integer, nullable=False)
    summary = Column(String(120), nullable=False)
