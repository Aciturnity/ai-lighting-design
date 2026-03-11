from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Body, UploadFile, File, status
from sqlmodel import Session, select, desc

try:
    from backend.app.config.database import get_db
    from backend.app.core.auth import get_current_active_user
    from backend.app.models.user import User
    from backend.app.models.store_info import StoreInfo
    from backend.app.core.oss_client import oss_client
    from backend.app.config.settings import settings
except ModuleNotFoundError:
    from app.config.database import get_db
    from app.core.auth import get_current_active_user
    from app.models.user import User
    from app.models.store_info import StoreInfo
    from app.core.oss_client import oss_client
    from app.config.settings import settings

router = APIRouter()

def _to_public_url(path: Optional[str]) -> Optional[str]:
    if not path:
        return None
    if path.startswith("http"):
        return path
    return oss_client.get_file_url(path)

@router.post("/upload-qrcode", summary="上传店铺二维码")
async def upload_store_qrcode(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user)
) -> Any:
    # 验证文件类型
    if file.content_type not in settings.ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不支持的文件类型，仅支持: {', '.join(settings.ALLOWED_IMAGE_TYPES)}"
        )
        
    file_content = await file.read()
    
    # 上传到OSS (使用 stores 目录)
    success, file_path, _ = oss_client.upload_image_with_thumbnail(
        file_content,
        file.filename or "qrcode.jpg",
        "stores/"
    )

    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="文件上传失败"
        )
        
    return {"url": _to_public_url(file_path)}


@router.post("/create", summary="创建店铺")
async def create_store(
    store_id: str = Body(..., embed=True),
    store_name: str = Body(..., embed=True),
    qrcode_url: Optional[str] = Body(None, embed=True),
    service_type: Optional[str] = Body(None, embed=True),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    store = StoreInfo(
        user_id=current_user.id,
        store_id=store_id,
        store_name=store_name,
        qrcode_url=qrcode_url,
        service_type=service_type
    )
    db.add(store)
    db.commit()
    db.refresh(store)
    return store

@router.get("/list", summary="获取店铺列表")
async def list_stores(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    stores = db.execute(
        select(StoreInfo)
        .where(StoreInfo.user_id == current_user.id)
        .order_by(desc(StoreInfo.created_at))
    ).scalars().all()
    return stores

@router.put("/update", summary="更新店铺")
async def update_store(
    id: int = Body(..., embed=True),
    store_id: Optional[str] = Body(None, embed=True),
    store_name: Optional[str] = Body(None, embed=True),
    qrcode_url: Optional[str] = Body(None, embed=True),
    service_type: Optional[str] = Body(None, embed=True),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    store = db.get(StoreInfo, id)
    if not store or store.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="店铺不存在")
    
    if store_id is not None:
        store.store_id = store_id
    if store_name is not None:
        store.store_name = store_name
    if qrcode_url is not None:
        store.qrcode_url = qrcode_url
    if service_type is not None:
        store.service_type = service_type
        
    db.add(store)
    db.commit()
    db.refresh(store)
    return store

@router.delete("/delete", summary="删除店铺")
async def delete_store(
    id: int = Body(..., embed=True),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    store = db.get(StoreInfo, id)
    if not store or store.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="店铺不存在")
        
    db.delete(store)
    db.commit()
    return {"status": "success"}
