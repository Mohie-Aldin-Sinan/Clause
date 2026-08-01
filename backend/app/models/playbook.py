from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, Float
from sqlalchemy.orm import relationship
from app.database import Base

class PlaybookRule(Base):
    __tablename__ = "playbook_rules"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    clause_type = Column(String(100), nullable=False) # e.g. "Indemnification"
    condition = Column(String(255), nullable=False)   # e.g. "contains 'unlimited'"
    threshold = Column(Float, nullable=True)          # e.g. risk score threshold
    action = Column(String(255), nullable=False)      # e.g. "Flag as High Risk"
    is_active = Column(Boolean, default=True)

    user = relationship("User", back_populates="playbook_rules")

class LearnedSuggestion(Base):
    __tablename__ = "learned_suggestions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    clause_type = Column(String(100), nullable=False)
    rejection_count = Column(Integer, default=0)
    suggested_rule = Column(String(255), nullable=True) # Text of the rule derived
    is_accepted = Column(Boolean, default=False)
    
    user = relationship("User", back_populates="learned_suggestions")

class CommunityBenchmark(Base):
    __tablename__ = "community_benchmarks"

    id = Column(Integer, primary_key=True, index=True)
    clause_type = Column(String(100), unique=True, index=True, nullable=False)
    average_risk_score = Column(Float, nullable=True)
    common_language = Column(String, nullable=True)
    benchmark_text = Column(String, nullable=True) # Generative aggregated text
