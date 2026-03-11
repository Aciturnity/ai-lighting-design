from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field
from sqlalchemy import Column, String, Integer, DateTime, Index

try:
    from backend.app.core.utils import get_china_time
except ModuleNotFoundError:
    from app.core.utils import get_china_time


class NoteGenerateInfo(SQLModel, table=True):
    __tablename__ = "note_generate_info"

    id: Optional[int] = Field(default=None, primary_key=True)
    note_original_info: Optional[int] = Field(sa_column=Column(Integer))
    note_generate_37oss_img_url: Optional[str] = Field(sa_column=Column(String(255)))
    note_original_info_url: Optional[str] = Field(sa_column=Column(String(255)))
    prompt: Optional[str] = Field(sa_column=Column(String(1000)))
    created_at: datetime = Field(default_factory=get_china_time, sa_column=Column(DateTime(timezone=True), nullable=False))
    updated_at: datetime = Field(default_factory=get_china_time, sa_column=Column(DateTime(timezone=True), nullable=False))
    user_id: Optional[int] = Field(default=None, foreign_key="users.id")

    __table_args__ = (
        Index("idx_note_generate_user_id", "user_id"),
        Index("idx_note_generate_original_id", "note_original_info"),
    )
