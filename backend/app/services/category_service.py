from typing import List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_

try:
    from backend.app.models.category import Category
    from backend.app.models.material import Material
except ModuleNotFoundError:
    from app.models.category import Category
    from app.models.material import Material


def get_category_by_id(db: Session, *, user_id: int, category_id: int) -> Optional[Category]:
    return (
        db.query(Category)
        .filter(and_(Category.id == category_id, Category.user_id == user_id))
        .first()
    )


def ensure_category_belongs_to_user(db: Session, *, user_id: int, category_id: Optional[int]) -> bool:
    if category_id is None:
        return True
    return (
        db.query(Category)
        .filter(and_(Category.id == category_id, Category.user_id == user_id))
        .first()
        is not None
    )


def create_category(
    db: Session,
    *,
    user_id: int,
    name: str,
    parent_id: Optional[int] = None,
    description: Optional[str] = None,
    sort_order: int = 0,
) -> Category:
    # 父分类校验（若提供）
    if parent_id is not None:
        parent = get_category_by_id(db, user_id=user_id, category_id=parent_id)
        if not parent:
            raise ValueError("父分类不存在或不属于当前用户")

    # 同级重名校验
    exists = (
        db.query(Category)
        .filter(and_(Category.user_id == user_id, Category.parent_id == parent_id, Category.name == name))
        .first()
    )
    if exists:
        raise ValueError("同级目录下已存在同名分类")

    category = Category(
        user_id=user_id,
        name=name,
        parent_id=parent_id,
        description=description,
        sort_order=sort_order,
    )
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


def list_categories(
    db: Session,
    *,
    user_id: int,
    parent_id: Optional[int] = None,
) -> List[Category]:
    query = db.query(Category).filter(Category.user_id == user_id)
    if parent_id is None:
        return query.order_by(Category.sort_order.asc(), Category.created_at.asc()).all()
    return (
        query.filter(Category.parent_id == parent_id)
        .order_by(Category.sort_order.asc(), Category.created_at.asc())
        .all()
    )


def update_category(
    db: Session,
    *,
    user_id: int,
    category_id: int,
    update_data: dict,
) -> Optional[Category]:
    category = get_category_by_id(db, user_id=user_id, category_id=category_id)
    if not category:
        return None

    # 如移动父分类或重命名，做校验
    new_parent_id = update_data.get("parent_id", category.parent_id)
    new_name = update_data.get("name", category.name)

    if new_parent_id is not None:
        parent = get_category_by_id(db, user_id=user_id, category_id=new_parent_id)
        if not parent:
            raise ValueError("父分类不存在或不属于当前用户")

        # 循环校验：不能将分类移动到自身或自身的子孙下面
        if new_parent_id == category_id:
            raise ValueError("不能移动到自己下面")

        # 逐级向上回溯，若遇到自身则形成环
        current_id = new_parent_id
        while current_id is not None:
            if current_id == category_id:
                raise ValueError("不能移动到自己的子分类下")
            parent_node = get_category_by_id(db, user_id=user_id, category_id=current_id)
            if not parent_node:
                break
            current_id = parent_node.parent_id

    # 同级重名校验（排除自身）
    exists = (
        db.query(Category)
        .filter(
            and_(
                Category.user_id == user_id,
                Category.parent_id == new_parent_id,
                Category.name == new_name,
                Category.id != category_id,
            )
        )
        .first()
    )
    if exists:
        raise ValueError("同级目录下已存在同名分类")

    for field, value in update_data.items():
        setattr(category, field, value)

    db.add(category)
    db.commit()
    db.refresh(category)
    return category


def delete_category(db: Session, *, user_id: int, category_id: int) -> bool:
    category = get_category_by_id(db, user_id=user_id, category_id=category_id)
    if not category:
        return False

    # 非空校验：存在子分类或素材则拒绝删除
    has_children = db.query(Category).filter(
        and_(Category.user_id == user_id, Category.parent_id == category_id)
    ).count() > 0

    has_materials = db.query(Material).filter(
        and_(Material.user_id == user_id, Material.category_id == category_id)
    ).count() > 0

    if has_children or has_materials:
        raise ValueError("分类非空，包含子分类或素材，无法删除")

    db.delete(category)
    db.commit()
    return True
