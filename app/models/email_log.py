from sqlalchemy import Column, DateTime, Integer, String, Text, func

from app.database import db


class EmailLog(db.Model):
    __tablename__ = "email_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    recipient_email = Column(String, nullable=True)
    subject = Column(String, nullable=False)
    event_type = Column(String, nullable=False)
    reference_id = Column(Integer, nullable=True)
    status = Column(String(10), nullable=False)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
