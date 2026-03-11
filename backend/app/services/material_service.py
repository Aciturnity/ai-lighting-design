from typing import List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func

try:
    from backend.app.models.material import Material
    from backend.app.models.category import Category
    from backend.app.services.category_service import ensure_category_belongs_to_user
    from backend.app.core.oss_client import oss_client
except ModuleNotFoundError:
    from app.models.material import Material
    from app.models.category import Category
    from app.services.category_service import ensure_category_belongs_to_user
    from app.core.oss_client import oss_client


def get_leaf_category_ids(db: Session, user_id: int, parent_category_id: int) -> List[int]:
    """
    递归获取指定分类下所有叶子节点的分类ID

    Args:
        db: 数据库会话
        user_id: 用户ID
        parent_category_id: 父分类ID

    Returns:
        叶子节点分类ID列表
    """
    leaf_category_ids = []

    def _find_leaf_nodes(category_id: int):
        # 查找当前分类的子分类
        children = db.query(Category).filter(
            and_(Category.parent_id == category_id, Category.user_id == user_id)
        ).all()

        if not children:  # 没有子分类，是叶子节点
            leaf_category_ids.append(category_id)
        else:  # 有子分类，递归查找
            for child in children:
                _find_leaf_nodes(child.id)

    _find_leaf_nodes(parent_category_id)
    return leaf_category_ids


def create_material(
    db: Session,
    *,
    user_id: int,
    category_id: Optional[int],
    original_filename: str,
    file_path: str,
    thumbnail_path: Optional[str],
    file_size: int,
    file_type: str,
    width: Optional[int],
    height: Optional[int],
    tags: Optional[List[str]],
) -> Material:
    # 分类归属校验（如提供分类）
    if category_id is not None:
        if not ensure_category_belongs_to_user(db, user_id=user_id, category_id=category_id):
            raise ValueError("分类不存在或不属于当前用户")
    filename = file_path.split("/")[-1]
    material = Material(
        user_id=user_id,
        category_id=category_id,
        original_filename=original_filename,
        filename=filename,
        file_path=file_path,
        thumbnail_path=thumbnail_path,
        file_size=file_size,
        file_type=file_type,
        width=width,
        height=height,
        tags=tags or [],
    )

    db.add(material)
    db.commit()
    db.refresh(material)
    return material


def list_materials(
    db: Session,
    *,
    user_id: int,
    page: int,
    size: int,
    category_id: Optional[int] = None,
    search: Optional[str] = None,
    is_ai_generated: Optional[bool] = None,
    recursive: Optional[bool] = False,
) -> Tuple[List[Material], int]:
    query = db.query(Material).filter(Material.user_id == user_id)

    if category_id is not None:
        if recursive:
            # 递归查询：获取当前分类下所有叶子节点的素材
            leaf_category_ids = get_leaf_category_ids(db, user_id, category_id)
            if leaf_category_ids:
                query = query.filter(Material.category_id.in_(leaf_category_ids))
            else:
                # 如果没有叶子节点，返回空结果
                return [], 0
        else:
            # 常规查询：只查询当前分类的素材
            query = query.filter(Material.category_id == category_id)

    if is_ai_generated is not None:
        query = query.filter(Material.is_ai_generated == is_ai_generated)

    if search:
        search_pattern = f"%{search}%"
        query = query.filter(
            or_(
                Material.original_filename.ilike(search_pattern),
                func.cast(Material.tags, func.TEXT).ilike(search_pattern),
            )
        )

    total = query.count()
    materials = (
        query.order_by(Material.created_at.desc()).offset((page - 1) * size).limit(size).all()
    )
    return materials, total


def get_material_by_id(db: Session, *, user_id: int, material_id: int) -> Optional[Material]:
    return (
        db.query(Material)
        .filter(and_(Material.id == material_id, Material.user_id == user_id))
        .first()
    )


def update_material_fields(
    db: Session,
    *,
    user_id: int,
    material_id: int,
    update_data: dict,
) -> Optional[Material]:
    material = get_material_by_id(db, user_id=user_id, material_id=material_id)
    if not material:
        return None

    # 若更新分类，需要校验分类归属
    if "category_id" in update_data and update_data.get("category_id") is not None:
        new_category_id = update_data.get("category_id")
        if not ensure_category_belongs_to_user(db, user_id=user_id, category_id=new_category_id):
            raise ValueError("分类不存在或不属于当前用户")
    for field, value in update_data.items():
        setattr(material, field, value)
    db.add(material)
    db.commit()
    db.refresh(material)
    return material


def delete_material(db: Session, *, user_id: int, material_id: int) -> bool:
    material = get_material_by_id(db, user_id=user_id, material_id=material_id)
    if not material:
        return False

    if material.file_path:
        oss_client.delete_file(material.file_path)
    if material.thumbnail_path:
        oss_client.delete_file(material.thumbnail_path)

    db.delete(material)
    db.commit()
    return True


def batch_delete_materials(db: Session, *, user_id: int, material_ids: List[int]) -> int:
    if not material_ids:
        return 0

    materials = (
        db.query(Material)
        .filter(and_(Material.id.in_(material_ids), Material.user_id == user_id))
        .all()
    )

    for material in materials:
        if material.file_path:
            oss_client.delete_file(material.file_path)
        if material.thumbnail_path:
            oss_client.delete_file(material.thumbnail_path)

    deleted_count = (
        db.query(Material)
        .filter(and_(Material.id.in_(material_ids), Material.user_id == user_id))
        .delete(synchronize_session=False)
    )
    db.commit()
    return deleted_count