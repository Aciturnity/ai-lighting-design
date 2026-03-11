from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field
from sqlalchemy import Column, String, Integer, DateTime, Index, UniqueConstraint

try:
    from backend.app.core.utils import get_china_time
except ModuleNotFoundError:
    from app.core.utils import get_china_time

class NoteOriginalInfo(SQLModel, table=True):
    __tablename__ = "note_original_info"

    id: Optional[int] = Field(default=None, primary_key=True)
    note_id: Optional[str] = Field(sa_column=Column(String(30)))
    note_original_material_xhs_url_img: Optional[str] = Field(sa_column=Column(String(255)))
    note_original_material_37oss_url_img: Optional[str] = Field(sa_column=Column(String(255)))
    created_at: datetime = Field(default_factory=get_china_time, sa_column=Column(DateTime(timezone=True), nullable=False))
    updated_at: datetime = Field(default_factory=get_china_time, sa_column=Column(DateTime(timezone=True), nullable=False))
    user_id: Optional[int] = Field(default=None, foreign_key="users.id")

    __table_args__ = (
        Index("idx_note_original_user_id", "user_id"),
        Index("idx_note_original_note_id", "note_id"),
        UniqueConstraint("user_id", "note_original_material_xhs_url_img", name="uniq_user_xhs_img"),
    )
