from sqlalchemy import Column, BigInteger, Integer, Float, DateTime, JSON, func
from app.core.database import Base


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    raw_post_id = Column(BigInteger, nullable=False)
    extracted_json = Column(JSON)
    confidence = Column(Float, default=0.0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
