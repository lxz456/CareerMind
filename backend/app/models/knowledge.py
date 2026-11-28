# CareerMind AI Knowledge Models
# 面试题 / 学习资源业务表；FTS5 提供 BM25，ChromaDB 提供向量召回。
import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, Text, JSON, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class InterviewQuestion(Base):
    __tablename__ = "interview_questions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    question: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)   # technical | behavioral
    difficulty: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)  # easy | medium | hard
    topic: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    expected_points: Mapped[list | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class LearningResource(Base):
    __tablename__ = "learning_resources"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)  # course | book | documentation | tutorial | paper
    url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    topic: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class QuestionFavorite(Base):
    __tablename__ = 'question_favorites'

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
    question_id: Mapped[str] = mapped_column(String(64), ForeignKey('interview_questions.id', ondelete='CASCADE'), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    reference_answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    reference_answer_source: Mapped[str | None] = mapped_column(String(24), nullable=True)
    reference_answer_updated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
