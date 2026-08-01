from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum, Float, Boolean
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum
from app.database import Base

class ContractStatus(str, enum.Enum):
    processing = "processing"
    completed = "completed"
    error = "error"

class Contract(Base):
    __tablename__ = "contracts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    status = Column(Enum(ContractStatus), default=ContractStatus.processing)
    overall_risk_score = Column(Float, nullable=True)
    
    # Store S3/R2 keys
    file_key = Column(String(255), nullable=False) 
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    owner = relationship("User", back_populates="contracts")
    versions = relationship("ContractVersion", back_populates="contract", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="contract", cascade="all, delete-orphan")
    date_alerts = relationship("DateAlert", back_populates="contract", cascade="all, delete-orphan")
    rounds = relationship("NegotiationRound", back_populates="contract", cascade="all, delete-orphan")
    clause_comments = relationship("ClauseComment", cascade="all, delete-orphan")
    clause_decisions = relationship("ClauseDecision", cascade="all, delete-orphan")

class ContractVersion(Base):
    __tablename__ = "contract_versions"

    id = Column(Integer, primary_key=True, index=True)
    contract_id = Column(Integer, ForeignKey("contracts.id", ondelete="CASCADE"), nullable=False)
    version_number = Column(Integer, nullable=False)
    file_key = Column(String(255), nullable=False) # R2 key for this version (PDF or DOCX)
    notes = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    contract = relationship("Contract", back_populates="versions")
    clauses = relationship("Clause", back_populates="version", cascade="all, delete-orphan")

class DateAlert(Base):
    __tablename__ = "date_alerts"

    id = Column(Integer, primary_key=True, index=True)
    contract_id = Column(Integer, ForeignKey("contracts.id", ondelete="CASCADE"), nullable=False)
    alert_name = Column(String(255), nullable=False)
    alert_date = Column(DateTime(timezone=True), nullable=False)
    is_active = Column(Boolean, default=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    contract = relationship("Contract", back_populates="date_alerts")
