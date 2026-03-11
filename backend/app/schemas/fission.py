from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class NoteOriginalInfoCreate(BaseModel):
    note_id: str
    note_original_material_xhs_url_img: str
    note_original_material_37oss_url_img: str


class NoteOriginalInfoUpdate(BaseModel):
    note_id: Optional[str] = None
    note_original_material_xhs_url_img: Optional[str] = None
    note_original_material_37oss_url_img: Optional[str] = None


class NoteOriginalInfoItem(BaseModel):
    id: int
    note_id: Optional[str] = None
    note_original_material_xhs_url_img: Optional[str] = None
    note_original_material_37oss_url_img: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    user_id: Optional[int] = None

    class Config:
        from_attributes = True


class NoteOriginalInfoList(BaseModel):
    items: List[NoteOriginalInfoItem]
    total: int
    page: int
    size: int
    pages: int


class FissionUploadBatchRequest(BaseModel):
    note_id: str = Field(...)
    image_urls: List[str] = Field(default_factory=list)


class FissionUploadResult(BaseModel):
    id: int
    note_id: str
    note_original_material_xhs_url_img: str
    note_original_material_37oss_url_img: str
    created_at: datetime


class FissionUploadResponse(BaseModel):
    items: List[FissionUploadResult]


class NoteGenerateItem(BaseModel):
    id: int
    note_original_info: Optional[int] = None
    note_original_info_url: Optional[str] = None
    note_generate_37oss_img_url: Optional[str] = None
    prompt: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    user_id: Optional[int] = None

    class Config:
        from_attributes = True


class NoteGenerateList(BaseModel):
    items: List[NoteGenerateItem]


class GenerateUploadUrlsPayload(BaseModel):
    original_url: str
    urls: List[str]
    original_id: Optional[int] = None
    prompt: Optional[str] = None
    note_id: Optional[str] = None


class NoteSummaryItem(BaseModel):
    id: Optional[int] = None
    note_id: str
    title: Optional[str] = None
    desc: Optional[str] = None
    cover_image_url: Optional[str] = None
    author: Optional[str] = None
    images: Optional[List[str]] = None
    stats: Optional[dict] = None
    source_url: Optional[str] = None
    publish_time: Optional[str] = None
    original_count: int
    generated_count: int
    latest_time: Optional[datetime] = None
    status: Optional[int] = 0


class NoteSummaryList(BaseModel):
    items: List[NoteSummaryItem]


class NoteOriginalUrlItem(BaseModel):
    original_id: int
    original_url: str
    generated_count: int


class NoteOriginalUrlList(BaseModel):
    items: List[NoteOriginalUrlItem]


class NoteCollectPayload(BaseModel):
    note_id: str
    title: Optional[str] = None
    desc: Optional[str] = None
    author: Optional[str] = None
    source_url: Optional[str] = None
    publish_time: Optional[str] = None
    tags: Optional[List[str]] = None
    stats: Optional[dict] = None
    cover_image_url: Optional[str] = None
    latest_collect_time: Optional[datetime] = None
    images: Optional[List[str]] = None


class UpdateNoteStatusPayload(BaseModel):
    status: int


class FissionNoteItem(BaseModel):
    id: int
    title: Optional[str] = None
    content: Optional[str] = None
    images: List[str] = []
    created_at: datetime
    status: Optional[int] = 0
    source_note_id: str
    source_note_title: Optional[str] = None
    task_id: Optional[str] = None
    approve_status: Optional[int] = 0
    approve_suggest: Optional[str] = None

    class Config:
        from_attributes = True


class ReviewCreate(BaseModel):
    note_ids: List[int]


class ReviewSubmit(BaseModel):
    note_id: int
    approve_status: int
    approve_suggest: Optional[str] = None



class FissionNoteList(BaseModel):
    items: List[FissionNoteItem]
