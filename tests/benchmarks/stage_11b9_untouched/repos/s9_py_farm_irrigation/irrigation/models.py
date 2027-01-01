"""SQLAlchemy models for farm irrigation zones and valve runs."""

from sqlalchemy import Column, Float, ForeignKey, Integer, String
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class Plot(Base):
    __tablename__ = "plots"
    id = Column(Integer, primary_key=True)
    crop_name = Column(String, nullable=False)
    hectares = Column(Float, nullable=False)


class ValveRun(Base):
    __tablename__ = "valve_runs"
    id = Column(Integer, primary_key=True)
    plot_id = Column(Integer, ForeignKey("plots.id"), nullable=False)
    liters_dispensed = Column(Float, nullable=False)
