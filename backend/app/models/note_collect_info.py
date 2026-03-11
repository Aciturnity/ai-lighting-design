from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field
from sqlalchemy import Column, String, Integer, DateTime, Index, UniqueConstraint, Text

try:
    from backend.app.core.utils import get_china_time
except ModuleNotFoundError:
    from app.core.utils import get_china_time

class NoteCollectInfo(SQLModel, table=True):
    __tablename__ = "note_collect_info"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[int] = Field(default=None, foreign_key="users.id")
    note_id: Optional[str] = Field(sa_column=Column(String(30)))
    title: Optional[str] = Field(sa_column=Column(String(255)))
    desc: Optional[str] = Field(sa_column=Column(Text))
    author: Optional[str] = Field(sa_column=Column(String(100)))
    source_url: Optional[str] = Field(sa_column=Column(String(255)))
    publish_time: Optional[str] = Field(sa_column=Column(String(50)))
    tags_json: Optional[str] = Field(sa_column=Column(Text))
    stats_json: Optional[str] = Field(sa_column=Column(Text))
    cover_image_url: Optional[str] = Field(sa_column=Column(String(255)))
    images_json: Optional[str] = Field(sa_column=Column(Text))
    status: Optional[int] = Field(default=0, sa_column=Column(Integer))
    latest_collect_time: Optional[datetime] = Field(default=None, sa_column=Column(DateTime(timezone=True)))
    created_at: datetime = Field(default_factory=get_china_time, sa_column=Column(DateTime(timezone=True), nullable=False))
    updated_at: datetime = Field(default_factory=get_china_time, sa_column=Column(DateTime(timezone=True), nullable=False))

    __table_args__ = (
        Index("idx_note_collect_user_id", "user_id"),
        UniqueConstraint("user_id", "note_id", name="uniq_user_note_id"),
    )
