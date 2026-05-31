from sqlalchemy import Column, BigInteger, Integer, String, Text, Boolean, DateTime, JSON, func
from app.core.database import Base


class RawPost(Base):
    __tablename__ = "raw_posts"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    source_id = Column(Integer, nullable=False)
    external_id = Column(String(100), unique=True)
    content = Column(Text, nullable=False)
    media_urls = Column(JSON)
    fetched_at = Column(DateTime(timezone=True), server_default=func.now())
    processed = Column(Boolean, default=False)
