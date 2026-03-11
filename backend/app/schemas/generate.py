from typing import List, Optional, Set, Any
from pydantic import BaseModel

class ImitationItem(BaseModel):
    id: int
    url: str

class OriginalItem(BaseModel):
    id: int
    url: str
    imitations: List[ImitationItem]

class NoteMatrixItem(BaseModel):
    note_id: str
    title: Optional[str]
    content: Optional[str]
    cover: Optional[str]
    originals: List[OriginalItem]

class NoteMatrixResponse(BaseModel):
    items: List[NoteMatrixItem]

# 生成任务配置
class GenerateConfig(BaseModel):
    keywords: str
    negativeWords: Optional[str] = ""
    limit: int = 5
    style: str = "种草风"

# 矩阵行输入
class MatrixRowInput(BaseModel):
    original_id: int
    selected_imitations: List[int]

# 创建生成任务请求
class GenerateTaskRequest(BaseModel):
    source_note_id: str
    source_title: Optional[str] = None
    source_content: Optional[str] = None
    config: GenerateConfig
    matrix: List[MatrixRowInput]

# 生成结果项
class GenerateResultItem(BaseModel):
    id: int
    title: str
    content: str
    images: List[str]
    created_at: str

class GenerateTaskResponse(BaseModel):
    items: List[GenerateResultItem]

# 异步任务响应
class TaskCreateResponse(BaseModel):
    task_id: str
    message: str

class TaskStatusResponse(BaseModel):
    task_id: str
    status: str
    current: int
    total: int
    items: List[GenerateResultItem] # 已生成的列表
