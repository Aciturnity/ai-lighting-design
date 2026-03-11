import datetime
from typing import List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, inspect
import json

try:
    from backend.app.models.note_original_info import NoteOriginalInfo
    from backend.app.models.note_generate_info import NoteGenerateInfo
    from backend.app.models.note_collect_info import NoteCollectInfo
except ModuleNotFoundError:
    from app.models.note_original_info import NoteOriginalInfo
    from app.models.note_generate_info import NoteGenerateInfo
    from app.models.note_collect_info import NoteCollectInfo


def _safe_json_loads(s: Optional[str], default):
    try:
        if s is None:
            return default
        return json.loads(s)
    except Exception:
        return default

def create_note_original_info(
    db: Session,
    *,
    user_id: int,
    note_id: str,
    xhs_url_img: str,
    oss_url_img: str,
) -> NoteOriginalInfo:
    exists = (
        db.query(NoteOriginalInfo)
        .filter(
            and_(
                NoteOriginalInfo.user_id == user_id,
                NoteOriginalInfo.note_original_material_xhs_url_img == xhs_url_img,
            )
        )
        .first()
    )
    if exists:
        return exists
    record = NoteOriginalInfo(
        user_id=user_id,
        note_id=note_id,
        note_original_material_xhs_url_img=xhs_url_img,
        note_original_material_37oss_url_img=oss_url_img,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def create_note_original_infos_batch(
    db: Session,
    *,
    user_id: int,
    note_id: str,
    pairs: List[Tuple[str, str]],
) -> List[NoteOriginalInfo]:
    if not pairs:
        return []
    incoming_xhs = [x for x, _ in pairs]
    existing_xhs = (
        db.query(NoteOriginalInfo.note_original_material_xhs_url_img)
        .filter(
            and_(
                NoteOriginalInfo.user_id == user_id,
                NoteOriginalInfo.note_original_material_xhs_url_img.in_(incoming_xhs),
            )
        )
        .all()
    )
    existing_set = {row[0] for row in existing_xhs}
    to_create = [
        NoteOriginalInfo(
            user_id=user_id,
            note_id=note_id,
            note_original_material_xhs_url_img=xhs,
            note_original_material_37oss_url_img=oss,
        )
        for xhs, oss in pairs
        if xhs not in existing_set
    ]
    if not to_create:
        return []
    db.add_all(to_create)
    db.commit()
    for r in to_create:
        db.refresh(r)
    return to_create


def list_note_original_infos(
    db: Session,
    *,
    user_id: int,
    page: int,
    size: int,
    search: Optional[str] = None,
) -> Tuple[List[NoteOriginalInfo], int]:
    query = db.query(NoteOriginalInfo).filter(NoteOriginalInfo.user_id == user_id)
    if search:
        pattern = f"%{search}%"
        query = query.filter(or_(NoteOriginalInfo.note_id.ilike(pattern)))
    total = query.count()
    items = query.order_by(NoteOriginalInfo.created_at.desc()).offset((page - 1) * size).limit(size).all()
    return items, total


def get_note_original_info_by_id(db: Session, *, user_id: int, record_id: int) -> Optional[NoteOriginalInfo]:
    return (
        db.query(NoteOriginalInfo)
        .filter(and_(NoteOriginalInfo.id == record_id, NoteOriginalInfo.user_id == user_id))
        .first()
    )


def update_note_original_info_fields(
    db: Session,
    *,
    user_id: int,
    record_id: int,
    update_data: dict,
) -> Optional[NoteOriginalInfo]:
    record = get_note_original_info_by_id(db, user_id=user_id, record_id=record_id)
    if not record:
        return None
    for field, value in update_data.items():
        setattr(record, field, value)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def delete_note_original_info(db: Session, *, user_id: int, record_id: int) -> bool:
    record = get_note_original_info_by_id(db, user_id=user_id, record_id=record_id)
    if not record:
        return False
    db.delete(record)
    db.commit()
    return True


def batch_delete_note_original_infos(db: Session, *, user_id: int, record_ids: List[int]) -> int:
    if not record_ids:
        return 0
    deleted_count = (
        db.query(NoteOriginalInfo)
        .filter(and_(NoteOriginalInfo.id.in_(record_ids), NoteOriginalInfo.user_id == user_id))
        .delete(synchronize_session=False)
    )
    db.commit()
    return deleted_count


def find_original_by_note_and_xhs_url(
    db: Session,
    *,
    user_id: int,
    note_id: str,
    xhs_url: str,
) -> Optional[NoteOriginalInfo]:
    return (
        db.query(NoteOriginalInfo)
        .filter(
            and_(
                NoteOriginalInfo.user_id == user_id,
                NoteOriginalInfo.note_id == note_id,
                NoteOriginalInfo.note_original_material_xhs_url_img == xhs_url,
            )
        )
        .first()
    )


def create_note_generate_infos_batch(
    db: Session,
    *,
    user_id: int,
    original_url: str,
    oss_urls: List[str],
    original_id: Optional[int] = None,
    prompt: Optional[str] = None,
) -> List[NoteGenerateInfo]:
    records = [
        NoteGenerateInfo(
            user_id=user_id,
            note_original_info=original_id,
            note_original_info_url=original_url,
            note_generate_37oss_img_url=url,
            prompt=prompt,
        )
        for url in oss_urls
    ]
    if not records:
        return []
    db.add_all(records)
    db.commit()
    for r in records:
        db.refresh(r)
    return records


def list_note_generate_by_original(
    db: Session,
    *,
    user_id: int,
    original_id: int,
) -> List[NoteGenerateInfo]:
    return (
        db.query(NoteGenerateInfo)
        .filter(
            and_(NoteGenerateInfo.user_id == user_id, NoteGenerateInfo.note_original_info == original_id)
        )
        .order_by(NoteGenerateInfo.created_at.desc())
        .all()
    )


def list_note_generate_by_original_url(
    db: Session,
    *,
    user_id: int,
    original_url: str,
) -> List[NoteGenerateInfo]:
    return (
        db.query(NoteGenerateInfo)
        .filter(
            and_(NoteGenerateInfo.user_id == user_id, NoteGenerateInfo.note_original_info_url == original_url)
        )
        .order_by(NoteGenerateInfo.created_at.desc())
        .all()
    )


def get_note_generate_info_by_id(db: Session, *, user_id: int, record_id: int) -> Optional[NoteGenerateInfo]:
    return (
        db.query(NoteGenerateInfo)
        .filter(and_(NoteGenerateInfo.id == record_id, NoteGenerateInfo.user_id == user_id))
        .first()
    )


def delete_note_generate_info(db: Session, *, user_id: int, record_id: int) -> bool:
    record = get_note_generate_info_by_id(db, user_id=user_id, record_id=record_id)
    if not record:
        return False
    db.delete(record)
    db.commit()
    return True


def list_original_urls_with_counts(
    db: Session,
    *,
    user_id: int,
    note_id: str,
) -> List[Tuple[int, str, int]]:
    originals = (
        db.query(NoteOriginalInfo.id, NoteOriginalInfo.note_original_material_37oss_url_img)
        .filter(and_(NoteOriginalInfo.user_id == user_id, NoteOriginalInfo.note_id == note_id))
        .order_by(NoteOriginalInfo.created_at.desc())
        .all()
    )
    if not originals:
        return []
    id_list = [oid for (oid, _) in originals]
    counts = (
        db.query(NoteGenerateInfo.note_original_info, func.count(NoteGenerateInfo.id))
        .filter(and_(NoteGenerateInfo.user_id == user_id, NoteGenerateInfo.note_original_info.in_(id_list)))
        .group_by(NoteGenerateInfo.note_original_info)
        .all()
    )
    count_map = {k: v for k, v in counts}
    return [(oid, url, count_map.get(oid, 0)) for (oid, url) in originals]


def upsert_note_collect_info(
    db: Session,
    *,
    user_id: int,
    note_id: str,
    title: Optional[str] = None,
    desc: Optional[str] = None,
    author: Optional[str] = None,
    source_url: Optional[str] = None,
    publish_time: Optional[str] = None,
    tags: Optional[List[str]] = None,
    stats: Optional[dict] = None,
    cover_image_url: Optional[str] = None,
    latest_collect_time: Optional[datetime] = None,
    images: Optional[List[str]] = None,
) -> NoteCollectInfo:
    record = (
        db.query(NoteCollectInfo)
        .filter(and_(NoteCollectInfo.user_id == user_id, NoteCollectInfo.note_id == note_id))
        .first()
    )
    if record:
        record.title = title or record.title
        record.desc = desc or record.desc
        record.author = author or record.author
        record.source_url = source_url or record.source_url
        record.publish_time = publish_time or record.publish_time
        record.tags_json = json.dumps(tags or [])
        record.stats_json = json.dumps(stats or {})
        record.cover_image_url = cover_image_url or record.cover_image_url
        record.latest_collect_time = latest_collect_time or record.latest_collect_time
        if images is not None:
            record.images_json = json.dumps(images or [])
        db.add(record)
        db.commit()
        db.refresh(record)
        return record
    record = NoteCollectInfo(
        user_id=user_id,
        note_id=note_id,
        title=title,
        desc=desc,
        author=author,
        source_url=source_url,
        publish_time=publish_time,
        tags_json=json.dumps(tags or []),
        stats_json=json.dumps(stats or {}),
        cover_image_url=cover_image_url,
        latest_collect_time=latest_collect_time,
        images_json=json.dumps(images or []),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def list_notes_summary(
    db: Session,
    *,
    user_id: int,
    status: Optional[int] = None,
) -> List[dict]:
    records = (
        db.query(
            NoteCollectInfo.id,
            NoteCollectInfo.note_id,
            NoteCollectInfo.title,
            NoteCollectInfo.desc,
            NoteCollectInfo.cover_image_url,
            NoteCollectInfo.author,
            NoteCollectInfo.stats_json,
            NoteCollectInfo.source_url,
            NoteCollectInfo.publish_time,
            NoteCollectInfo.latest_collect_time,
            NoteCollectInfo.images_json,
            NoteCollectInfo.status,
        )
        .filter(NoteCollectInfo.user_id == user_id)
        .filter(NoteCollectInfo.status == status) if status is not None else db.query(
            NoteCollectInfo.id,
            NoteCollectInfo.note_id,
            NoteCollectInfo.title,
            NoteCollectInfo.desc,
            NoteCollectInfo.cover_image_url,
            NoteCollectInfo.author,
            NoteCollectInfo.stats_json,
            NoteCollectInfo.source_url,
            NoteCollectInfo.publish_time,
            NoteCollectInfo.latest_collect_time,
            NoteCollectInfo.images_json,
            NoteCollectInfo.status,
        ).filter(NoteCollectInfo.user_id == user_id)
    )
    records = (
        records
        .order_by(func.isnull(NoteCollectInfo.latest_collect_time), NoteCollectInfo.latest_collect_time.desc())
        .all()
    )
    result: List[dict] = []
    for r in records:
        (
            rec_id,
            note_id,
            title,
            desc,
            cover,
            author,
            stats_json,
            source_url,
            publish_time,
            latest_collect_time,
            images_json,
            row_status,
        ) = r
        original_count = (
            db.query(func.count(NoteOriginalInfo.id))
            .filter(and_(NoteOriginalInfo.user_id == user_id, NoteOriginalInfo.note_id == note_id))
            .scalar()
            or 0
        )
        generated_count = (
            db.query(func.count(NoteGenerateInfo.id))
            .filter(
                and_(
                    NoteGenerateInfo.user_id == user_id,
                    NoteGenerateInfo.note_original_info_url.in_(
                        db.query(NoteOriginalInfo.note_original_material_xhs_url_img)
                        .filter(
                            and_(
                                NoteOriginalInfo.user_id == user_id,
                                NoteOriginalInfo.note_id == note_id,
                            )
                        )
                        .scalar_subquery()
                    ),
                )
            )
            .scalar()
            or 0
        )
        item = {
            "id": rec_id,
            "note_id": note_id or "",
            "title": title,
            "desc": desc,
            "cover_image_url": cover,
            "author": author,
            "images": _safe_json_loads(images_json, []),
            "stats": _safe_json_loads(stats_json, {}),
            "source_url": source_url,
            "publish_time": publish_time,
            "original_count": original_count,
            "generated_count": generated_count,
            "latest_time": (latest_collect_time.isoformat() if latest_collect_time else None),
            "status": row_status,
        }
        result.append(item)
    return result


def update_note_status(
    db: Session,
    *,
    user_id: int,
    record_id: int,
    status: int,
) -> NoteCollectInfo:
    insp = inspect(db.get_bind())
    cols = {c['name'] for c in insp.get_columns(NoteCollectInfo.__tablename__)}
    if 'status' not in cols:
        raise RuntimeError('Column "status" does not exist on note_collect_info, please run migration.')
    record = (
        db.query(NoteCollectInfo)
        .filter(and_(NoteCollectInfo.id == record_id, NoteCollectInfo.user_id == user_id))
        .first()
    )
    if not record:
        raise RuntimeError('Record not found')
    record.status = status
    record.updated_at = datetime.datetime.utcnow()
    db.add(record)
    db.commit()
    db.refresh(record)
    return record
