"""
灯具采购销售管理API接口
提供采购管理、库存管理、销售管理等功能
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query, Body
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, Field

try:
    from backend.app.config.database import get_db
    from backend.app.core.auth import get_current_active_user
    from backend.app.models.user import User
except ModuleNotFoundError:
    from app.config.database import get_db
    from app.core.auth import get_current_active_user
    from app.models.user import User

router = APIRouter()


class PurchaseOrderBase(BaseModel):
    supplier: str = Field(..., description="供应商")
    product: str = Field(..., description="产品名称")
    quantity: int = Field(..., description="数量")
    amount: float = Field(..., description="金额")


class PurchaseOrderCreate(PurchaseOrderBase):
    pass


class PurchaseOrderResponse(PurchaseOrderBase):
    id: str
    user_id: int
    status: str = "pending"
    create_time: str

    class Config:
        from_attributes = True


class InventoryItemBase(BaseModel):
    sku: str = Field(..., description="SKU")
    name: str = Field(..., description="产品名称")
    brand: str = Field(..., description="品牌")
    stock: int = Field(..., description="库存数量")
    price: float = Field(..., description="单价")
    location: str = Field(..., description="库位")


class InventoryItemResponse(InventoryItemBase):
    id: int
    
    class Config:
        from_attributes = True


class SalesOrderBase(BaseModel):
    customer: str = Field(..., description="客户名称")
    product: str = Field(..., description="产品名称")
    quantity: int = Field(..., description="数量")
    amount: float = Field(..., description="金额")


class SalesOrderCreate(SalesOrderBase):
    pass


class SalesOrderResponse(SalesOrderBase):
    id: str
    user_id: int
    status: str = "pending"
    create_time: str

    class Config:
        from_attributes = True


class StatisticsResponse(BaseModel):
    total_purchase_amount: float
    total_sales_amount: float
    total_inventory: int
    low_stock_count: int


_purchase_orders: List[dict] = []
_sales_orders: List[dict] = []
_inventory: List[dict] = []
_purchase_counter = 0
_sales_counter = 0
_inventory_counter = 0


def _init_sample_data():
    global _inventory, _inventory_counter
    
    if _inventory:
        return
    
    sample_inventory = [
        {"sku": "SKU001", "name": "LED吸顶灯 48W 智能调光版", "brand": "OPPLE", "stock": 35, "price": 899, "location": "A-01-01"},
        {"sku": "SKU002", "name": "LED筒灯 7W 防眩款", "brand": "HAO", "stock": 8, "price": 89, "location": "A-02-03"},
        {"sku": "SKU003", "name": "LED灯带 RGB 14.4W/m", "brand": "皓工", "stock": 120, "price": 45, "location": "B-01-02"},
        {"sku": "SKU004", "name": "智能开关 触控版", "brand": "OPPLE", "stock": 5, "price": 199, "location": "B-02-01"},
        {"sku": "SKU005", "name": "LED射灯 12W 可调角", "brand": "HAO", "stock": 45, "price": 129, "location": "A-03-01"},
        {"sku": "SKU006", "name": "LED轨道灯 30W", "brand": "皓工", "stock": 22, "price": 299, "location": "A-04-02"},
        {"sku": "SKU007", "name": "LED面板灯 36W", "brand": "OPPLE", "stock": 3, "price": 259, "location": "B-03-01"},
        {"sku": "SKU008", "name": "LED灯管 T8 18W", "brand": "HAO", "stock": 88, "price": 35, "location": "C-01-01"},
    ]
    
    for item in sample_inventory:
        _inventory_counter += 1
        item["id"] = _inventory_counter
        _inventory.append(item)


@router.get("/statistics", response_model=StatisticsResponse, summary="获取统计数据")
async def get_statistics(
    current_user: User = Depends(get_current_active_user)
):
    _init_sample_data()
    
    total_purchase = sum(o["amount"] for o in _purchase_orders if o["user_id"] == current_user.id)
    total_sales = sum(o["amount"] for o in _sales_orders if o["user_id"] == current_user.id)
    total_inventory = sum(item["stock"] for item in _inventory)
    low_stock_count = sum(1 for item in _inventory if item["stock"] < 10)
    
    return StatisticsResponse(
        total_purchase_amount=total_purchase,
        total_sales_amount=total_sales,
        total_inventory=total_inventory,
        low_stock_count=low_stock_count
    )


@router.get("/purchase", response_model=List[PurchaseOrderResponse], summary="获取采购订单列表")
async def list_purchase_orders(
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: User = Depends(get_current_active_user)
):
    results = [o for o in _purchase_orders if o["user_id"] == current_user.id]
    
    if status_filter:
        results = [o for o in results if o["status"] == status_filter]
    
    return [PurchaseOrderResponse(**o) for o in results]


@router.post("/purchase", response_model=PurchaseOrderResponse, summary="创建采购订单")
async def create_purchase_order(
    order: PurchaseOrderCreate,
    current_user: User = Depends(get_current_active_user)
):
    global _purchase_counter
    _purchase_counter += 1
    
    new_order = {
        "id": f"PO{datetime.now().strftime('%Y%m%d')}{_purchase_counter:03d}",
        "user_id": current_user.id,
        "supplier": order.supplier,
        "product": order.product,
        "quantity": order.quantity,
        "amount": order.amount,
        "status": "pending",
        "create_time": datetime.now().strftime("%Y-%m-%d")
    }
    
    _purchase_orders.append(new_order)
    return PurchaseOrderResponse(**new_order)


@router.post("/purchase/{order_id}/complete", response_model=PurchaseOrderResponse, summary="完成采购")
async def complete_purchase_order(
    order_id: str,
    current_user: User = Depends(get_current_active_user)
):
    for order in _purchase_orders:
        if order["id"] == order_id and order["user_id"] == current_user.id:
            order["status"] = "completed"
            return PurchaseOrderResponse(**order)
    
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="订单不存在"
    )


@router.get("/inventory", response_model=List[InventoryItemResponse], summary="获取库存列表")
async def list_inventory(
    keyword: Optional[str] = Query(None),
    low_stock: bool = Query(False)
):
    _init_sample_data()
    
    results = _inventory
    
    if keyword:
        keyword_lower = keyword.lower()
        results = [item for item in results if 
                   keyword_lower in item["name"].lower() or 
                   keyword_lower in item["sku"].lower() or
                   keyword_lower in item["brand"].lower()]
    
    if low_stock:
        results = [item for item in results if item["stock"] < 10]
    
    return [InventoryItemResponse(**item) for item in results]


@router.put("/inventory/{item_id}", response_model=InventoryItemResponse, summary="更新库存")
async def update_inventory(
    item_id: int,
    stock: int = Body(..., embed=True),
    current_user: User = Depends(get_current_active_user)
):
    for item in _inventory:
        if item["id"] == item_id:
            item["stock"] = stock
            return InventoryItemResponse(**item)
    
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="库存项目不存在"
    )


@router.get("/sales", response_model=List[SalesOrderResponse], summary="获取销售订单列表")
async def list_sales_orders(
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: User = Depends(get_current_active_user)
):
    results = [o for o in _sales_orders if o["user_id"] == current_user.id]
    
    if status_filter:
        results = [o for o in results if o["status"] == status_filter]
    
    return [SalesOrderResponse(**o) for o in results]


@router.post("/sales", response_model=SalesOrderResponse, summary="创建销售订单")
async def create_sales_order(
    order: SalesOrderCreate,
    current_user: User = Depends(get_current_active_user)
):
    global _sales_counter
    _sales_counter += 1
    
    new_order = {
        "id": f"SO{datetime.now().strftime('%Y%m%d')}{_sales_counter:03d}",
        "user_id": current_user.id,
        "customer": order.customer,
        "product": order.product,
        "quantity": order.quantity,
        "amount": order.amount,
        "status": "pending",
        "create_time": datetime.now().strftime("%Y-%m-%d")
    }
    
    _sales_orders.append(new_order)
    return SalesOrderResponse(**new_order)


@router.post("/sales/{order_id}/complete", response_model=SalesOrderResponse, summary="完成销售")
async def complete_sales_order(
    order_id: str,
    current_user: User = Depends(get_current_active_user)
):
    for order in _sales_orders:
        if order["id"] == order_id and order["user_id"] == current_user.id:
            order["status"] = "completed"
            return SalesOrderResponse(**order)
    
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="订单不存在"
    )
