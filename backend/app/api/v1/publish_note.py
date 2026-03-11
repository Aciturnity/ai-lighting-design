import json
from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Body, status
from sqlmodel import Session, select, func, desc
from sqlalchemy import or_, case

try:
    from backend.app.config.database import get_db
    from backend.app.core.auth import get_current_active_user
    from backend.app.models.user import User
    from backend.app.models.note_publish_record import NotePublishRecord
    from backend.app.models.note_fission_info import NoteFissionInfo
    from backend.app.services.publish_service import batch_publish_to_boluo, sync_user_publish_status
except ModuleNotFoundError:
    from app.config.database import get_db
    from app.core.auth import get_current_active_user
    from app.models.user import User
    from app.models.note_publish_record import NotePublishRecord
    from app.models.note_fission_info import NoteFissionInfo
    from app.services.publish_service import batch_publish_to_boluo, sync_user_publish_status
router = APIRouter()

@router.post("/sync", summary="同步发布状态")
async def sync_status(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    同步当前用户的发布状态（拉取最新的 publish_note_id）
    """
    return await sync_user_publish_status(db, current_user.id)


@router.post("/batch-boluo", summary="批量发布到菠萝平台")
async def batch_publish_boluo(
    ids: List[int] = Body(..., embed=True),
    store_id: int = Body(..., alias="storeId", embed=True),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    批量发布到菠萝平台
    """
    return await batch_publish_to_boluo(db, ids, store_id, current_user)

@router.post("/create", summary="创建发布记录")
async def create_publish_record(
    fission_id: int = Body(..., embed=True),
    # task_id: Optional[str] = Body(None, embed=True), # 前端不需要传，直接从 fission_info 查
    advertiser_id: Optional[str] = Body(None, embed=True),
    title: Optional[str] = Body(None, embed=True),
    content: Optional[str] = Body(None, embed=True),
    images: Optional[List[str]] = Body(None, embed=True),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    创建一条发布记录（仅保存，不上传），同时可更新原素材的标题、正文和图片
    """
    # 检查并更新 fission_info
    fission_info = db.query(NoteFissionInfo).filter(
        NoteFissionInfo.id == fission_id,
        NoteFissionInfo.user_id == current_user.id
    ).first()

    if not fission_info:
        raise HTTPException(status_code=404, detail="裂变记录不存在")

    # 自动获取 task_id
    task_id = fission_info.task_id

    if fission_info and fission_info.approve_status != 1:
        if title is not None:
            fission_info.title = title
        if content is not None:
            fission_info.content = content
        if images is not None:
            fission_info.images_json = json.dumps(images)
        db.add(fission_info)

    # 检查是否存在
    record = db.query(NotePublishRecord).filter(NotePublishRecord.fission_id == fission_id).first()
    if record:
        # 如果已存在，确保 task_id 一致
        if task_id and record.task_id != task_id:
            record.task_id = task_id
            db.add(record)
        
        # 即使记录存在，上面的 fission_info 更新也需要提交
        db.commit()
        return {"id": record.id, "status": "existed"}
    
    # 创建新记录
    new_record = NotePublishRecord(
        user_id=current_user.id,
        fission_id=fission_id,
        task_id=task_id,
        advertiser_id=advertiser_id
    )
    db.add(new_record)
    db.commit()
    db.refresh(new_record)
    return {"id": new_record.id, "status": "created"}

@router.get("/folders", summary="获取发布记录文件夹列表(按task_id分组)")
async def list_publish_folders(
    page: int = 1,
    size: int = 20,
    keyword: Optional[str] = Query(None, description="搜索关键词(原笔记ID或标题)"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    获取发布记录文件夹列表，按 task_id 分组
    返回每个 task_id 下的记录数、最新创建时间、示例图片等
    """
    
    # 基础查询
    base_query = select(NotePublishRecord.task_id).where(NotePublishRecord.user_id == current_user.id)
    
    # 如果有关键词，先过滤出符合条件的 task_id
    if keyword:
        base_query = base_query.join(NoteFissionInfo, NotePublishRecord.fission_id == NoteFissionInfo.id).where(
            or_(
                NoteFissionInfo.source_note_title.like(f"%{keyword}%"),
                NoteFissionInfo.source_note_id.like(f"%{keyword}%")
            )
        )
    
    stats_subquery = (
        select(
            NotePublishRecord.task_id,
            func.max(NotePublishRecord.id).label("latest_id"),
            func.count(NotePublishRecord.id).label("count"),
            func.sum(case((NotePublishRecord.status == 1, 1), else_=0)).label("success_count"),
            func.sum(case((NotePublishRecord.status == 2, 1), else_=0)).label("fail_count"),
            func.sum(case((NotePublishRecord.boluo_status == 1, 1), else_=0)).label("boluo_success_count"),
            func.sum(case((NotePublishRecord.boluo_status == 2, 1), else_=0)).label("boluo_fail_count"),
            func.sum(case((NotePublishRecord.publish_note_id != None, 1), else_=0)).label("synced_count")
        )
        .where(NotePublishRecord.user_id == current_user.id)
        # 如果有关键词筛选，只统计符合条件的那些 task_id
        .where(NotePublishRecord.task_id.in_(base_query)) 
        .group_by(NotePublishRecord.task_id)
        .subquery()
    )

    # 2. 总数统计 (基于分组后的数量)
    total = db.scalar(select(func.count()).select_from(stats_subquery))

    stmt = (
        select(
            stats_subquery.c.task_id,
            stats_subquery.c.count,
            stats_subquery.c.success_count,
            stats_subquery.c.fail_count,
            stats_subquery.c.boluo_success_count,
            stats_subquery.c.boluo_fail_count,
            stats_subquery.c.synced_count,
            NotePublishRecord.created_at.label("latest_time"),
            NoteFissionInfo.images_json,
            NoteFissionInfo.source_note_title,
            NoteFissionInfo.source_note_id
        )
        .join(NotePublishRecord, NotePublishRecord.id == stats_subquery.c.latest_id)
        .join(NoteFissionInfo, NotePublishRecord.fission_id == NoteFissionInfo.id)
        .order_by(desc(NotePublishRecord.created_at))
        .offset((page - 1) * size)
        .limit(size)
    )

    rows = db.execute(stmt).all()

    items = []
    for r in rows:
        task_id = r.task_id
        count = r.count
        latest_time = r.latest_time
        source_note_id = r.source_note_id
        
        # 处理图片
        example_img = None
        if r.images_json:
            try:
                imgs = json.loads(r.images_json)
                if imgs:
                    example_img = imgs[0]
            except:
                pass
        
        items.append({
            "task_id": task_id,
            "real_task_id": task_id, 
            "count": count,
            "success_count": r.success_count,
            "fail_count": r.fail_count,
            "boluo_success_count": r.boluo_success_count,
            "boluo_fail_count": r.boluo_fail_count,
            "synced_count": r.synced_count,
            "latest_time": latest_time,
            "cover": example_img,
            "original_title": r.source_note_title,
            "source_note_id": source_note_id
        })
        
    return {
        "items": items,
        "total": total,
        "page": page,
        "size": size
    }


@router.get("/list", summary="获取发布记录列表")
async def list_publish_records(
    task_id: Optional[str] = Query(None, description="按任务ID筛选，如果不传则返回所有"),
    page: int = 1,
    size: int = 20,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    获取当前用户的发布记录列表
    """
    # 联表查询，获取裂变笔记的标题、图片、正文、关键词等信息
    query = (
        select(
            NotePublishRecord, 
            NoteFissionInfo.title, 
            NoteFissionInfo.images_json,
            NoteFissionInfo.content
        )
        .join(NoteFissionInfo, NotePublishRecord.fission_id == NoteFissionInfo.id)
        .where(NotePublishRecord.user_id == current_user.id)
    )
    
    # 筛选 task_id
    if task_id:
        query = query.where(NotePublishRecord.task_id == task_id)
    
    # 计算总数
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    
    # 分页查询
    results = db.execute(
        query.order_by(desc(NotePublishRecord.created_at))
        .offset((page - 1) * size)
        .limit(size)
    ).all()
    
    items = []
    for record, title, images_json, content in results:
        items.append({
            "id": record.id,
            "fission_id": record.fission_id,
            "temporary_id": record.temporary_id,
            "publish_note_id": record.publish_note_id,
            "advertiser_id": record.advertiser_id,
            "status": record.status,
            "created_at": record.created_at,
            "title": title,
            "images": images_json,
            "content": content,
            "boluo_status": getattr(record, "boluo_status", 0),
            "boluo_store_id": getattr(record, "boluo_store_id", None),
            "boluo_publish_time": getattr(record, "boluo_publish_time", None)
        })
    
    return {
        "total": total,
        "items": items,
        "page": page,
        "size": size
    }


@router.put("/update", summary="更新发布记录")
async def update_publish_record(
    fission_id: int = Body(..., embed=True),
    temporary_id: Optional[str] = Body(None, embed=True),
    advertiser_id: Optional[str] = Body(None, embed=True),
    publish_note_id: Optional[str] = Body(None, embed=True),
    status_val: Optional[int] = Body(None, alias="status", embed=True),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    更新发布记录（用于回填 temporary_id 等信息）
    """
    record = db.query(NotePublishRecord).filter(
        NotePublishRecord.fission_id == fission_id,
        NotePublishRecord.user_id == current_user.id
    ).first()
    
    if not record:
        raise HTTPException(status_code=404, detail="记录不存在")
        
    if temporary_id is not None:
        record.temporary_id = temporary_id
    if advertiser_id is not None:
        record.advertiser_id = advertiser_id
    if publish_note_id is not None:
        record.publish_note_id = publish_note_id
    if status_val is not None:
        record.status = status_val
        
    db.add(record)
    db.commit()
    db.refresh(record)
    
    return {"id": record.id, "status": "updated"}
