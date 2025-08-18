from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from .database import Base


def utc_now():
    """Return current UTC datetime"""
    return datetime.now(timezone.utc)


class ModerationRequest(Base):
    __tablename__ = "moderation_requests"
    id = Column(Integer, primary_key=True, index=True)
    content_type = Column(String)
    content_hash = Column(String, unique=True)
    status = Column(String, default="PENDING")
    created_at = Column(DateTime, default=utc_now)

    results = relationship("ModerationResult", back_populates="request")
    notifications = relationship("NotificationLog", back_populates="request")


class ModerationResult(Base):
    __tablename__ = "moderation_results"
    id = Column(Integer, primary_key=True)
    request_id = Column(Integer, ForeignKey("moderation_requests.id"))
    classification = Column(String)
    confidence = Column(Integer)
    reasoning = Column(Text)
    llm_response = Column(Text)

    request = relationship("ModerationRequest", back_populates="results")


class NotificationLog(Base):
    __tablename__ = "notification_logs"
    id = Column(Integer, primary_key=True)
    request_id = Column(Integer, ForeignKey("moderation_requests.id"))
    channel = Column(String)  # slack/email
    status = Column(String)  # sent/failed
    sent_at = Column(DateTime, default=utc_now)

    request = relationship("ModerationRequest", back_populates="notifications")
