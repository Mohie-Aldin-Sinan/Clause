from sqlalchemy import Column, Integer, String, Text, ForeignKey, Float
from sqlalchemy.orm import relationship
from app.database import Base

class Clause(Base):
    __tablename__ = "clauses"

    id = Column(Integer, primary_key=True, index=True)
    contract_version_id = Column(Integer, ForeignKey("contract_versions.id", ondelete="CASCADE"), nullable=False)
    
    # Position in the document
    page_number = Column(Integer, nullable=True)
    clause_index = Column(Integer, nullable=False) # Order within the text
    
    # Original content
    raw_text = Column(Text, nullable=False)
    
    # ML Pipeline Results
    clause_type = Column(String(100), index=True, nullable=True) # CUAD 41 categories
    risk_score = Column(Float, nullable=True) # XGBoost 0-1
    
    # Reasoning Output
    explanation = Column(Text, nullable=True)
    worst_case_scenario = Column(Text, nullable=True)
    suggested_language = Column(Text, nullable=True)
    
    # Validation
    is_hallucinated = Column(Integer, default=0)

    version = relationship("ContractVersion", back_populates="clauses")
