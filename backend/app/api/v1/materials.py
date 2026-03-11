"""
素材相关API接口
"""

from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File, Form
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func
import math

try:
    from backend.app.config.database import get_db
    from backend.app.config.settings import settings
    from backend.app.core.auth import get_current_active_user
    from backend.app.core.oss_client import oss_client
    from backend.app.models.user import User
    from backend.app.schemas.material import MaterialInfo, MaterialList, MaterialCreate, MaterialUpdate
    from backend.app.api.deps import get_pagination_params
    from backend.app.services.material_service import (
        create_material as svc_create_material,
        list_materials as svc_list_materials,
        get_material_by_id as svc_get_material_by_id,
        update_material_fields as svc_update_material_fields,
        delete_material as svc_delete_material,
        batch_delete_materials as svc_batch_delete_materials,
    )
except ModuleNotFoundError:
    from app.config.database import get_db
    from app.config.settings import settings
    from app.core.auth import get_current_active_user
    from app.core.oss_client import oss_client
    from app.models.user import User
    from app.schemas.material import MaterialInfo, MaterialList, MaterialCreate, MaterialUpdate
    from app.api.deps import get_pagination_params
    from app.services.material_service import (
        create_material as svc_create_material,
        list_materials as svc_list_materials,
        get_material_by_id as svc_get_material_by_id,
        update_material_fields as svc_update_material_fields,
        delete_material as svc_delete_material,
        batch_delete_materials as svc_batch_delete_materials,
    )

router = APIRouter()

def _to_public_url(path: Optional[str]) -> Optional[str]:
    if not path:
        return None
    if path.startswith(settings.OSS_BASE_URL):
        return path
    return oss_client.get_file_url(path)


@router.post("/upload", response_model=MaterialCreate, summary="上传素材")
async def upload_material(
    file: UploadFile = File(...),
    category_id: Optional[int] = Form(None),
    tags: Optional[str] = Form(None),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    上传素材文件

    - **file**: 图片文件
    - **category_id**: 分类ID（可选）
    - **tags**: 标签，多个标签用逗号分隔（可选）
    """
    # 验证文件类型
    if file.content_type not in settings.ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不支持的文件类型，仅支持: {', '.join(settings.ALLOWED_IMAGE_TYPES)}"
        )

    # 验证文件大小
    file_content = await file.read()
    if len(file_content) > settings.MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"文件大小超过限制 ({settings.MAX_FILE_SIZE / 1024 / 1024:.1f}MB)"
        )

    try:
        # 上传到OSS
        success, file_path, thumbnail_path = oss_client.upload_image_with_thumbnail(
            file_content,
            file.filename,
            settings.OSS_MATERIALS_DIR
        )

        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="文件上传失败"
            )

        # 获取图片尺寸
        from PIL import Image
        import io
        image = Image.open(io.BytesIO(file_content))
        width, height = image.size

        # 处理标签
        tag_list = []
        if tags:
            tag_list = [tag.strip() for tag in tags.split(",") if tag.strip()]

        try:
            material = svc_create_material(
                db,
                user_id=current_user.id,
                category_id=category_id,
                original_filename=file.filename,
                file_path=file_path,
                thumbnail_path=thumbnail_path,
                file_size=len(file_content),
                file_type=file.content_type,
                width=width,
                height=height,
                tags=tag_list,
            )
            created = MaterialCreate.model_validate(material)
            created.file_path = _to_public_url(created.file_path)
            created.thumbnail_path = _to_public_url(created.thumbnail_path) if created.thumbnail_path else None
            return created
        except ValueError as ve:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(ve)
            )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"处理文件时发生错误: {str(e)}"
        )


@router.get("/", response_model=MaterialList, summary="获取素材列表")
async def get_materials(
    category_id: Optional[int] = Query(None, description="分类ID"),
    search: Optional[str] = Query(None, description="搜索关键词"),
    is_ai_generated: Optional[bool] = Query(None, description="是否AI生成"),
    recursive: Optional[bool] = Query(False, description="是否递归查询子分类"),
    pagination = Depends(get_pagination_params),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    获取当前用户的素材列表

    - **category_id**: 按分类筛选
    - **search**: 按文件名或标签搜索
    - **is_ai_generated**: 按是否AI生成筛选
    - **recursive**: 是否递归查询子分类（当category_id不为None时有效）
    - **page**: 页码
    - **size**: 每页数量
    """
    materials, total = svc_list_materials(
        db,
        user_id=current_user.id,
        page=pagination.page,
        size=pagination.size,
        category_id=category_id,
        search=search,
        is_ai_generated=is_ai_generated,
        recursive=recursive,
    )
    pages = math.ceil(total / pagination.size)

    # 转换为响应格式
    items = [MaterialInfo.model_validate(material) for material in materials]
    for i in items:
        i.file_path = _to_public_url(i.file_path)
        i.thumbnail_path = _to_public_url(i.thumbnail_path) if i.thumbnail_path else None

    return MaterialList(
        items=items,
        total=total,
        page=pagination.page,
        size=pagination.size,
        pages=pages
    )


@router.get("/{material_id}", response_model=MaterialInfo, summary="获取素材详情")
async def get_material(
    material_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    获取指定素材的详细信息
    """
    material = svc_get_material_by_id(db, user_id=current_user.id, material_id=material_id)

    if not material:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="素材不存在"
        )

    item = MaterialInfo.model_validate(material)
    item.file_path = _to_public_url(item.file_path)
    item.thumbnail_path = _to_public_url(item.thumbnail_path) if item.thumbnail_path else None
    return item

@router.put("/{material_id}", response_model=MaterialInfo, summary="更新素材信息")
async def update_material(
    material_id: int,
    material_update: MaterialUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    更新素材信息（仅允许更新分类和标签）

    - **category_id**: 分类ID（可选）
    - **tags**: 标签列表（可选）
    """
    try:
        material = svc_update_material_fields(
            db,
            user_id=current_user.id,
            material_id=material_id,
            update_data=material_update.model_dump(exclude_unset=True),
        )
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))

    if not material:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="素材不存在"
        )

    return MaterialInfo.model_validate(material)


@router.delete("/{material_id}", summary="删除素材")
async def delete_material(
    material_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    删除指定素材
    """
    deleted = svc_delete_material(db, user_id=current_user.id, material_id=material_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="素材不存在")
    return {"code": 200, "message": "删除成功"}


@router.delete("/batch", summary="批量删除素材")
async def batch_delete_materials(
    material_ids: List[int],
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    批量删除素材

    - **material_ids**: 素材ID列表
    """
    if not material_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="请提供要删除的素材ID列表"
        )

    deleted_count = svc_batch_delete_materials(db, user_id=current_user.id, material_ids=material_ids)
    if deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="未找到要删除的素材")
    return {"code": 200, "message": f"成功删除{deleted_count}个素材"}