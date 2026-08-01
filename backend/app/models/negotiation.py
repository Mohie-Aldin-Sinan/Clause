from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean, Float, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base

class NegotiationRound(Base):
    __tablename__ = "negotiation_rounds"

    id = Column(Integer, primary_key=True, index=True)
    contract_id = Column(Integer, ForeignKey("contracts.id", ondelete="CASCADE"), nullable=False)
    round_number = Column(Integer, nullable=False)
    
    # AI Diff
    ai_diff = Column(JSON, nullable=True) # Changes parsed from previous round
    notes = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    contract = relationship("Contract", back_populates="rounds")
    decisions = relationship("ClauseDecision", back_populates="negotiation_round")

class NegotiationOutcome(Base):
    __tablename__ = "negotiation_outcomes"

    id = Column(Integer, primary_key=True, index=True)
    clause_type = Column(String(100), nullable=False)
    original_text = Column(Text, nullable=False)
    final_text = Column(Text, nullable=False)
    was_accepted = Column(Boolean, nullable=False)
    risk_score_diff = Column(Float, nullable=True) # Did the risk shrink?
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class OtherPartyAccess(Base):
    __tablename__ = "other_party_access"

    id = Column(Integer, primary_key=True, index=True)
    contract_id = Column(Integer, ForeignKey("contracts.id", ondelete="CASCADE"), nullable=False)
    access_token = Column(String(255), unique=True, index=True, nullable=False)
    email = Column(String(255), nullable=True)
    can_edit = Column(Boolean, default=False)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    comments = relationship("ClauseComment", back_populates="other_party_access")


class ClauseComment(Base):
    __tablename__ = "clause_comments"

    id = Column(Integer, primary_key=True, index=True)
    contract_id = Column(Integer, ForeignKey("contracts.id", ondelete="CASCADE"), nullable=False)
    clause_id = Column(Integer, ForeignKey("clauses.id", ondelete="SET NULL"), nullable=True)
    clause_index = Column(Integer, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    other_party_access_id = Column(Integer, ForeignKey("other_party_access.id", ondelete="SET NULL"), nullable=True)
    author_type = Column(String(50), nullable=False, default="founder")
    author_name = Column(String(255), nullable=True)
    content = Column(Text, nullable=False)
    is_internal = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User")
    other_party_access = relationship("OtherPartyAccess", back_populates="comments")


class ClauseDecision(Base):
    __tablename__ = "clause_decisions"

    id = Column(Integer, primary_key=True, index=True)
    contract_id = Column(Integer, ForeignKey("contracts.id", ondelete="CASCADE"), nullable=False)
    clause_id = Column(Integer, ForeignKey("clauses.id", ondelete="SET NULL"), nullable=True)
    clause_index = Column(Integer, nullable=False)
    negotiation_round_id = Column(Integer, ForeignKey("negotiation_rounds.id", ondelete="SET NULL"), nullable=True)
    created_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    decision = Column(String(50), nullable=False)
    rationale = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    negotiation_round = relationship("NegotiationRound", back_populates="decisions")
    user = relationship("User")

class Feedback(Base):
    __tablename__ = "feedback"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    clause_id = Column(Integer, ForeignKey("clauses.id", ondelete="CASCADE"), nullable=True)
    
    content = Column(Text, nullable=False)
    rating = Column(Integer, nullable=True) # e.g. 1-5
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="feedback")
