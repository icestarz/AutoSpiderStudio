from sqlalchemy import Column, Integer, String, Text, JSON, DateTime, Enum as SQLEnum, Boolean
from sqlalchemy.sql import func
from core.database import Base
from schemas.task import TaskStatus

class Task(Base):
    __tablename__ = "tasks"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    flow_data = Column(JSON, default={"nodes": [], "edges": []})
    schedule_enabled = Column(Boolean, default=False)
    schedule_config = Column(JSON, default={})
    recent_run_at = Column(DateTime(timezone=True), nullable=True)
    status = Column(SQLEnum(TaskStatus), default=TaskStatus.DRAFT)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

class Execution(Base):
    __tablename__ = "executions"
    
    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, nullable=False)
    status = Column(String(50), default="pending")
    result = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
