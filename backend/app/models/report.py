from sqlalchemy import Column, Integer, Text, DateTime, ForeignKey, Float, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base

class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    contract_id = Column(Integer, ForeignKey("contracts.id", ondelete="CASCADE"), nullable=False)
    
    # Store LangGraph structured output
    full_analysis = Column(JSON, nullable=False)
    
    calculated_risk_score = Column(Float, nullable=True) # Pipeline output risk score
    playbook_violations = Column(JSON, nullable=True) # Detailed list of violations
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    contract = relationship("Contract", back_populates="reports")
