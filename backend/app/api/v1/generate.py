import asyncio
import json
import traceback
from typing import Any, List, Dict, Optional

from logging import Logger
from fastapi import APIRouter, Depends, Body, WebSocket, UploadFile, File, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import and_
from uvicorn import logging

try:
    from backend.app.core.celery_app import celery_app
    from backend.app.config.database import get_db
    from backend.app.core.auth import get_current_active_user
    from backend.app.models.user import User
    from backend.app.models.note_collect_info import NoteCollectInfo
    from backend.app.models.note_original_info import NoteOriginalInfo
    from backend.app.models.note_generate_info import NoteGenerateInfo
    from backend.app.models.note_fission_info import NoteFissionInfo
    from backend.app.core.oss_client import oss_client
    from backend.app.config.settings import settings
    from backend.app.schemas.generate import (
        NoteMatrixResponse,
        NoteMatrixItem,
        OriginalItem,
        ImitationItem,
        GenerateTaskRequest,
        GenerateTaskResponse,
        GenerateResultItem,
        TaskCreateResponse,
        TaskStatusResponse
    )
    from backend.app.tasks.generate_tasks import generate_notes_task_batch
except ModuleNotFoundError:
    from app.core.celery_app import celery_app
    from app.config.database import get_db
    from app.core.auth import get_current_active_user
    from app.models.user import User
    from app.models.note_collect_info import NoteCollectInfo
    from app.models.note_original_info import NoteOriginalInfo
    from app.models.note_generate_info import NoteGenerateInfo
    from app.models.note_fission_info import NoteFissionInfo
    from app.core.oss_client import oss_client
    from app.config.settings import settings
    from app.schemas.generate import (
        NoteMatrixResponse,
        NoteMatrixItem,
        OriginalItem,
        ImitationItem,
        GenerateTaskRequest,
        GenerateTaskResponse,
        GenerateResultItem,
        TaskCreateResponse,
        TaskStatusResponse
    )
    from app.tasks.generate_tasks import generate_notes_task_batch

router = APIRouter()

def _to_public_url(path: Optional[str]) -> Optional[str]:
    if not path:
        return None
    if path.startswith("http://") or path.startswith("https://"):
        return path
    return oss_client.get_file_url(path)


@router.get("/matrix/list", response_model=NoteMatrixResponse, summary="获取笔记矩阵数据(原图+仿图)")
async def list_note_matrix(
        note_id: Optional[str] = None,
        current_user: User = Depends(get_current_active_user),
        db: Session = Depends(get_db)
) -> Any:
    # 1. 先查 note_collect_info 拿到笔记基础信息
    # 如果指定了 note_id 则只查该笔记，否则查所有 status=1 (已处理) 的笔记
    notes_query = db.query(NoteCollectInfo).filter(NoteCollectInfo.user_id == current_user.id)
    if note_id:
        notes_query = notes_query.filter(NoteCollectInfo.note_id == note_id)
    else:
        # 默认只展示那些已经有原图上传记录的笔记，或者状态为1的
        # 这里简单起见，先按 update_time 倒序取前 20 条，避免数据量过大
        # 实际业务中通常是 status=1 代表已进入加工流程
        notes_query = notes_query.filter(NoteCollectInfo.status == 1)

    notes = notes_query.order_by(NoteCollectInfo.updated_at.desc()).limit(20).all()

    if not notes:
        return NoteMatrixResponse(items=[])

    result_items: List[NoteMatrixItem] = []
    target_note_ids = [n.note_id for n in notes]

    # 2. 查所有相关的原图 note_original_info
    originals = (
        db.query(NoteOriginalInfo)
        .filter(
            and_(
                NoteOriginalInfo.user_id == current_user.id,
                NoteOriginalInfo.note_id.in_(target_note_ids)
            )
        )
        .order_by(NoteOriginalInfo.created_at.asc()) # 按上传顺序
        .all()
    )

    if not originals:
        # 没有原图，直接返回空结构
        for n in notes:
            result_items.append(NoteMatrixItem(
                note_id=n.note_id,
                title=n.title,
                content=n.desc,
                cover=n.cover_image_url,
                originals=[]
            ))
        return NoteMatrixResponse(items=result_items)

    # 构造 original_id -> [imitation] 的映射
    original_ids = [o.id for o in originals]

    # 3. 查所有相关的仿图 note_generate_info
    # 关联条件：note_generate_info.note_original_info == note_original_info.id
    # 或者是 note_generate_info.note_original_info_url == note_original_info.note_original_material_xhs_url_img
    # 优先使用ID关联
    generated = (
        db.query(NoteGenerateInfo)
        .filter(
            and_(
                NoteGenerateInfo.user_id == current_user.id,
                NoteGenerateInfo.note_original_info.in_(original_ids)
            )
        )
        .order_by(NoteGenerateInfo.created_at.desc())
        .all()
    )

    # 内存分组
    imitation_map: Dict[int, List[ImitationItem]] = {}
    for g in generated:
        oid = g.note_original_info
        if oid not in imitation_map:
            imitation_map[oid] = []

        url = _to_public_url(g.note_generate_37oss_img_url)
        if url:
            imitation_map[oid].append(ImitationItem(id=g.id, url=url))

    # 4. 组装最终结构
    # note_id -> [OriginalItem]
    note_originals_map: Dict[str, List[OriginalItem]] = {}

    for o in originals:
        nid = o.note_id
        if nid not in note_originals_map:
            note_originals_map[nid] = []

        # 获取该原图对应的仿图
        imitations = imitation_map.get(o.id, [])

        # 原图URL转换
        o_url = _to_public_url(o.note_original_material_37oss_url_img) or o.note_original_material_xhs_url_img

        note_originals_map[nid].append(OriginalItem(
            id=o.id,
            url=o_url or "",
            imitations=imitations
        ))

    for n in notes:
        # 优先使用已转存的第一张原图作为封面，防止原始链接失效
        note_originals = note_originals_map.get(n.note_id, [])
        cover_url = n.cover_image_url
        if note_originals and note_originals[0].url:
            cover_url = note_originals[0].url
            
        result_items.append(NoteMatrixItem(
            note_id=n.note_id,
            title=n.title,
            content=n.desc,
            cover=cover_url,
            originals=note_originals
        ))

    return NoteMatrixResponse(items=result_items)


@router.post("/create", response_model=TaskCreateResponse, summary="创建智能生成任务(异步)")
async def create_generate_task(
    payload: GenerateTaskRequest = Body(...),
    current_user: User = Depends(get_current_active_user),
) -> Any:
    """
    提交生成任务到Celery队列，返回任务ID
    """
    # 转换为字典以便序列化
    matrix_data = [row.model_dump() for row in payload.matrix]
    config_data = payload.config.model_dump()
    
    # 提交异步任务
    task = generate_notes_task_batch.delay(
        user_id=current_user.id,
        source_note_id=payload.source_note_id,
        source_title=payload.source_title,
        source_content=payload.source_content,
        matrix_data=matrix_data,
        config_data=config_data
    )
    
    return TaskCreateResponse(task_id=task.id, message="任务已提交，正在后台生成中")


# WebSocket服务端
@router.websocket("/ws/task/{task_id}")
async def task_progress_ws(websocket: WebSocket, task_id: str):
    await websocket.accept()

    while True:
        # 从Redis读取最新状态
        task_result = celery_app.AsyncResult(task_id)

        # 发送给前端
        meta = task_result.info or {}
        total = meta.get('total') or 0
        current = meta.get('current') or 0
        progress = int(current * 100 / (total or 1)) if total or current else 0
        await websocket.send_json({
            'progress': progress,
            'current': current,
            'total': total,
            'batch': meta.get('batch_num', 0)
        })

        # 任务完成时关闭连接
        if task_result.state == 'SUCCESS':
            await websocket.close()
            break

        await asyncio.sleep(0.5)  # 更频繁的更新


@router.get("/task/{task_id}", response_model=TaskStatusResponse, summary="查询任务进度")
async def get_task_status(
    task_id: str, 
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    获取任务状态和进度
    """
    task_result = celery_app.AsyncResult(task_id)
    
    status = task_result.state
    # 如果任务失败，state可能是 FAILURE
    
    meta = task_result.info or {}
    
    # 默认值
    current = 0
    total = 0
    items = []
    
    if isinstance(meta, dict):
        current = meta.get('current', 0)
        total = meta.get('total', 0)
        items = meta.get('generated_items', [])
    elif isinstance(meta, Exception):
        # 任务失败时，info是Exception对象
        status = 'FAILURE'
        
    return TaskStatusResponse(
        task_id=task_id,
        status=status,
        current=current,
        total=total,
        items=items
    )


@router.post("/fission-note/{record_id}/images/upload")
async def upload_fission_note_images(
    record_id: int,
    files: List[UploadFile] = File(...),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    if not files:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="请提供要上传的文件")

    record = (
        db.query(NoteFissionInfo)
        .filter(and_(NoteFissionInfo.id == record_id, NoteFissionInfo.user_id == current_user.id))
        .first()
    )
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="记录不存在")

    uploaded_urls: List[str] = []

    async def _process(file: UploadFile):
        data = await file.read()
        success, file_path, _ = await asyncio.to_thread(
            oss_client.upload_image_with_thumbnail,
            data,
            file.filename or "image.jpg",
            settings.OSS_MATERIALS_DIR,
        )
        if not success:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="上传失败")
        url = _to_public_url(file_path)
        return url

    tasks = [asyncio.create_task(_process(f)) for f in files]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    for r in results:
        if isinstance(r, Exception):
            continue
        if r:
            uploaded_urls.append(r)

    try:
        current_list: List[str] = []
        try:
            current_list = json.loads(record.images_json or "[]")
        except Exception:
            current_list = []
        merged = current_list + uploaded_urls
        record.images_json = json.dumps(merged)
        db.add(record)
        db.commit()
        db.refresh(record)
        return {"images": merged, "added": uploaded_urls}
    except Exception as e:
        error_msg = f"程序发生异常:\n{traceback.format_exc()}"
        Logger.error(f"处理失败: {error_msg}")
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.put("/fission-note/{record_id}/images")
async def update_fission_note_images(
    record_id: int,
    payload: Dict[str, Any] = Body(...),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    images: List[str] = payload.get("images") or []
    record = (
        db.query(NoteFissionInfo)
        .filter(and_(NoteFissionInfo.id == record_id, NoteFissionInfo.user_id == current_user.id))
        .first()
    )
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="记录不存在")

    try:
        record.images_json = json.dumps(images)
        db.add(record)
        db.commit()
        db.refresh(record)
        return {"images": images}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
