from sqlalchemy import Column, BigInteger, Integer, String, Text, DateTime, ForeignKey, func
from app.core.database import Base


class AlertSent(Base):
    __tablename__ = "alerts_sent"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    alert_text = Column(Text, nullable=False)
    opportunity_id = Column(BigInteger, ForeignKey("analysis_results.id"))
    sent_at = Column(DateTime(timezone=True), server_default=func.now())
    channel = Column(String(10))  # whatsapp, push
