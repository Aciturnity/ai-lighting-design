"""
灯具方案审核API接口
提供方案审核、审核记录管理等功能
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query, Body
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, Field
import os
import json

try:
    from backend.app.config.database import get_db
    from backend.app.core.auth import get_current_active_user
    from backend.app.models.user import User
except ModuleNotFoundError:
    from app.config.database import get_db
    from app.core.auth import get_current_active_user
    from app.models.user import User

router = APIRouter()

AUDIT_DATA_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "audit_schemes.json")


def _load_schemes() -> List[dict]:
    if os.path.exists(AUDIT_DATA_FILE):
        try:
            with open(AUDIT_DATA_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            pass
    return []


def _save_schemes(schemes: List[dict]):
    with open(AUDIT_DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(schemes, f, ensure_ascii=False, indent=2, default=str)


class AuditSchemeBase(BaseModel):
    name: str = Field(..., description="方案名称")
    customer: str = Field(..., description="客户名称")
    space_type: str = Field(..., description="空间类型")
    area: float = Field(..., description="面积")
    style: Optional[str] = Field(None, description="设计风格")
    budget: float = Field(..., description="预算")
    products: List[dict] = Field(default_factory=list, description="灯具清单")


class AuditSchemeCreate(AuditSchemeBase):
    pass


class AuditSchemeUpdate(BaseModel):
    name: Optional[str] = None
    customer: Optional[str] = None
    space_type: Optional[str] = None
    area: Optional[float] = None
    style: Optional[str] = None
    budget: Optional[float] = None
    products: Optional[List[dict]] = None
    status: Optional[str] = None
    audit_comment: Optional[str] = None


class AuditSchemeResponse(AuditSchemeBase):
    id: int
    user_id: int
    status: str = "pending"
    audit_comment: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class AuditListResponse(BaseModel):
    items: List[AuditSchemeResponse]
    total: int


_in_memory_schemes: List[dict] = _load_schemes()
_scheme_id_counter = max([s.get("id", 0) for s in _in_memory_schemes], default=0)


def _get_next_id() -> int:
    global _scheme_id_counter
    _scheme_id_counter += 1
    return _scheme_id_counter


def create_scheme_auto(final_design: dict, requirement: dict) -> Optional[int]:
    """自动创建审核方案（无需用户认证）"""
    try:
        scheme_id = _get_next_id()
        now = datetime.now()
        
        final_design_data = final_design.get("最终设计方案", {})
        total_budget = final_design_data.get("项目总预算（元）", 0)
        
        products = []
        for region_name, region_data in final_design_data.items():
            if region_name == "项目总预算（元）":
                continue
            if "推荐灯具" in region_data:
                for fixture in region_data["推荐灯具"]:
                    products.append({
                        "region": region_name,
                        "model": fixture.get("产品型号", ""),
                        "params": fixture.get("灯具参数", {}),
                        "quantity": fixture.get("灯具数量", 1),
                        "design_concept": region_data.get("设计理念", "")
                    })
        
        regions = requirement.get("功能区域", [])
        total_area = sum(r.get("面积", 0) for r in regions) if regions else 0
        
        new_scheme = {
            "id": scheme_id,
            "user_id": 1,
            "name": f"自动生成方案_{now.strftime('%Y%m%d_%H%M%S')}",
            "customer": "系统自动生成",
            "space_type": "office",
            "area": total_area,
            "style": None,
            "budget": total_budget,
            "products": products,
            "status": "pending",
            "audit_comment": None,
            "created_at": now,
            "updated_at": now
        }
        
        _in_memory_schemes.append(new_scheme)
        _save_schemes(_in_memory_schemes)
        return scheme_id
    except Exception as e:
        print(f"自动创建方案失败: {str(e)}")
        return None


@router.get("/schemes", response_model=AuditListResponse, summary="获取审核方案列表")
async def list_audit_schemes(
    status_filter: Optional[str] = Query(None, alias="status"),
    keyword: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    current_user: User = Depends(get_current_active_user)
):
    results = _in_memory_schemes.copy()
    
    if status_filter:
        results = [s for s in results if s["status"] == status_filter]
    
    if keyword:
        keyword_lower = keyword.lower()
        results = [s for s in results if keyword_lower in s["name"].lower()]
    
    total = len(results)
    start = (page - 1) * page_size
    end = start + page_size
    items = results[start:end]
    
    return AuditListResponse(items=[AuditSchemeResponse(**item) for item in items], total=total)


@router.post("/schemes", response_model=AuditSchemeResponse, summary="提交审核方案")
async def create_audit_scheme(
    scheme: AuditSchemeCreate,
    current_user: User = Depends(get_current_active_user)
):
    scheme_id = _get_next_id()
    now = datetime.now()
    
    new_scheme = {
        "id": scheme_id,
        "user_id": current_user.id,
        "name": scheme.name,
        "customer": scheme.customer,
        "space_type": scheme.space_type,
        "area": scheme.area,
        "style": scheme.style,
        "budget": scheme.budget,
        "products": scheme.products,
        "status": "pending",
        "audit_comment": None,
        "created_at": now,
        "updated_at": now
    }
    
    _in_memory_schemes.append(new_scheme)
    
    return AuditSchemeResponse(**new_scheme)


@router.get("/schemes/{scheme_id}", response_model=AuditSchemeResponse, summary="获取方案详情")
async def get_audit_scheme(
    scheme_id: int,
    current_user: User = Depends(get_current_active_user)
):
    for scheme in _in_memory_schemes:
        if scheme["id"] == scheme_id and scheme["user_id"] == current_user.id:
            return AuditSchemeResponse(**scheme)
    
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="方案不存在"
    )


@router.put("/schemes/{scheme_id}", response_model=AuditSchemeResponse, summary="更新审核方案")
async def update_audit_scheme(
    scheme_id: int,
    scheme_update: AuditSchemeUpdate,
    current_user: User = Depends(get_current_active_user)
):
    for scheme in _in_memory_schemes:
        if scheme["id"] == scheme_id and scheme["user_id"] == current_user.id:
            update_data = scheme_update.model_dump(exclude_unset=True)
            for field, value in update_data.items():
                if value is not None:
                    scheme[field] = value
            scheme["updated_at"] = datetime.now()
            return AuditSchemeResponse(**scheme)
    
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="方案不存在"
    )


@router.post("/schemes/{scheme_id}/approve", response_model=AuditSchemeResponse, summary="通过审核")
async def approve_scheme(
    scheme_id: int,
    comment: Optional[str] = Body(None, embed=True),
    current_user: User = Depends(get_current_active_user)
):
    for scheme in _in_memory_schemes:
        if scheme["id"] == scheme_id:
            if scheme["status"] != "pending":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="该方案已审核，无法重复操作"
                )
            scheme["status"] = "approved"
            scheme["audit_comment"] = comment
            scheme["updated_at"] = datetime.now()
            _save_schemes(_in_memory_schemes)
            return AuditSchemeResponse(**scheme)
    
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="方案不存在"
    )


@router.post("/schemes/{scheme_id}/reject", response_model=AuditSchemeResponse, summary="拒绝方案")
async def reject_scheme(
    scheme_id: int,
    reason: str = Body(..., embed=True),
    current_user: User = Depends(get_current_active_user)
):
    for scheme in _in_memory_schemes:
        if scheme["id"] == scheme_id:
            if scheme["status"] != "pending":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="该方案已审核，无法重复操作"
                )
            scheme["status"] = "rejected"
            scheme["audit_comment"] = reason
            scheme["updated_at"] = datetime.now()
            _save_schemes(_in_memory_schemes)
            return AuditSchemeResponse(**scheme)
    
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="方案不存在"
    )


@router.delete("/schemes/{scheme_id}", status_code=status.HTTP_204_NO_CONTENT, summary="删除方案")
async def delete_audit_scheme(
    scheme_id: int,
    current_user: User = Depends(get_current_active_user)
):
    global _in_memory_schemes
    for i, scheme in enumerate(_in_memory_schemes):
        if scheme["id"] == scheme_id and scheme["user_id"] == current_user.id:
            _in_memory_schemes.pop(i)
            return
    
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="方案不存在"
    )
