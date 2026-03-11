import json
import random
from typing import List, Dict, Any

from sqlalchemy.orm import Session
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

try:
    from backend.app.config.database import SessionLocal
    from backend.app.core.celery_app import celery_app
    from backend.app.models.note_fission_info import NoteFissionInfo
    from backend.app.models.note_generate_info import NoteGenerateInfo
    from backend.app.services.generate_service import mock_generate_content
    from backend.app.core.oss_client import oss_client
except ModuleNotFoundError:
    from app.config.database import SessionLocal
    from app.core.celery_app import celery_app
    from app.models.note_fission_info import NoteFissionInfo
    from app.models.note_generate_info import NoteGenerateInfo
    from app.services.generate_service import mock_generate_content
    from app.core.oss_client import oss_client


def get_db_session() -> Session:
    """为每个线程创建独立的数据库会话"""
    return SessionLocal()


def _to_public_url(path: str) -> str:
    if not path:
        return None
    if path.startswith("http://") or path.startswith("https://"):
        return path
    return oss_client.get_file_url(path)


def _generate_note_content_only(
        user_id: int,
        source_note_id: str,
        source_title: str,
        source_content: str,
        combo_ids: List[int],
        imitation_url_map: Dict[int, str],
        config_data: Dict[str, Any],
        idx: int
) -> Dict[str, Any]:
    """
    ⚡ 只生成笔记内容，不保存到数据库（内存操作）
    返回：生成好的笔记数据（准备批量入库）
    """
    try:
        # 组装图片列表
        image_urls = [imitation_url_map.get(iid, "") for iid in combo_ids]
        image_urls = [u for u in image_urls if u]

        # 调用生成逻辑
        title, content = mock_generate_content(
            config_data.get('keywords', ''),
            config_data.get('negativeWords', ''),
            source_title,
            source_content,
            image_urls,
            idx
        )

        # ⚡ 只返回数据，不操作数据库
        return {
            "user_id": user_id,
            "source_note_id": source_note_id,
            "source_note_title": source_title,
            "title": title,
            "content": content,
            "images": image_urls,
            "keywords": config_data.get('keywords', ''),
            "combo_ids": combo_ids,
            "idx": idx,
            "generated_at": datetime.now().isoformat()
        }
    except Exception as e:
        print(f"生成内容失败 item {idx}: {e}")
        raise e


def _batch_save_to_db(batch_results: List[Dict[str, Any]], batch_num: int, task_id: str) -> List[Dict[str, Any]]:
    """
    ⚡ 批量保存一批笔记到数据库
    返回：包含数据库ID的完整结果
    """
    if not batch_results:
        return []

    db = get_db_session()
    try:
        notes_to_add = []
        results_with_ids = []

        # 1. 准备批量插入的数据
        for i, result in enumerate(batch_results):
            fission_note = NoteFissionInfo(
                user_id=result['user_id'],
                source_note_id=result['source_note_id'],
                source_note_title=result.get('source_note_title'),
                title=result['title'],
                content=result['content'],
                images_json=json.dumps(result['images']),
                keywords=result['keywords'],
                task_id=task_id,
                status=0  # 草稿
            )
            notes_to_add.append(fission_note)

        # 2. 批量添加并刷新以获取主键
        db.add_all(notes_to_add)
        db.flush()
        db.commit()

        # 3. 刷新对象获取数据库ID
        for i, note in enumerate(notes_to_add):
            db.refresh(note)  # 获取自增ID
            original_result = batch_results[i]

            # 构建完整结果（包含数据库ID）
            full_result = {
                "id": note.id,
                "title": note.title,
                "content": note.content,
                "images": original_result['images'],
                "created_at": note.created_at.isoformat(),
                "batch_num": batch_num,
                "original_idx": original_result['idx'],
                "source_note_id": note.source_note_id,
                "source_note_title": note.source_note_title,
                "task_id": task_id
            }
            results_with_ids.append(full_result)

        print(f"✅ 第{batch_num}批: 成功入库 {len(results_with_ids)} 条笔记")
        return results_with_ids

    except Exception as e:
        db.rollback()
        print(f"❌ 第{batch_num}批批量入库失败: {e}")
        raise e
    finally:
        db.close()


def _fetch_imitation_url_map(matrix_data: List[Dict[str, Any]]) -> Dict[int, str]:
    """
    获取仿图URL映射
    """
    db = get_db_session()
    try:
        all_imitation_ids = []
        for row in matrix_data:
            all_imitation_ids.extend(row['selected_imitations'])

        imitation_records = db.query(NoteGenerateInfo).filter(
            NoteGenerateInfo.id.in_(all_imitation_ids)
        ).all()

        imitation_url_map = {
            r.id: _to_public_url(r.note_generate_37oss_img_url) or ""
            for r in imitation_records
        }
        return imitation_url_map
    finally:
        db.close()


def _generate_shuffled_unique_combinations(rows: List[List[int]]) -> List[List[int]]:
    """
    新算法：
    1. 找出最小长度 N_min (生成的篇数按照所有仿图的最小数量)
    2. 最小的一组图片的每一张都必须选中 -> 实际上所有组都取 N_min 张
    3. 其他组中的图片进行随机，但是其他组中的图片只能被用一次 -> 随机打乱后取前 N_min 张
    """
    if not rows:
        return []
    
    # 找出最小长度
    lengths = [len(r) for r in rows]
    if not lengths:
        return []
    
    min_len = min(lengths)
    if min_len == 0:
        return []
        
    # 处理每一行
    processed_rows = []
    for row in rows:
        # 复制并打乱，保证随机性且不重复使用
        r = list(row)
        random.shuffle(r)
        # 截取前 min_len 个
        processed_rows.append(r[:min_len])
        
    # 组合 (转置): 将每一列组合在一起
    # processed_rows is [ [A1..An], [B1..Bn], ... ]
    # zip(*processed_rows) -> [ (A1, B1..), (A2, B2..) ]
    combinations = [list(x) for x in zip(*processed_rows)]
    return combinations


def _run_batch_process(
        task_instance: Any,
        selected_combos: List[List[int]],
        user_id: int,
        source_note_id: str,
        source_title: str,
        source_content: str,
        imitation_url_map: Dict[int, str],
        config_data: Dict[str, Any],
        batch_size: int = 10,
        task_id: str = ""
) -> Dict[str, Any]:
    """
    ⚡ 新版：分批次生成和入库
    每批：并发生成 → 批量入库 → 更新进度
    """
    all_generated_results = []  # 所有已入库的结果
    total_count = len(selected_combos)

    # 计算总批次数
    if total_count == 0:
        return {
            'current': 0,
            'total': 0,
            'generated_items': [],
            'status': 'COMPLETED',
            'progress_percent': 100,
            'message': '没有需要生成的笔记'
        }

    total_batches = (total_count + batch_size - 1) // batch_size

    print(f"📦 开始处理 {total_count} 条笔记，分 {total_batches} 批，每批 {batch_size} 条")

    # 🔄 分批处理
    for batch_num in range(total_batches):
        batch_start = batch_num * batch_size
        batch_end = min(batch_start + batch_size, total_count)

        print(f"🔄 第 {batch_num + 1}/{total_batches} 批: 索引 {batch_start} 到 {batch_end}")

        # 1. ⚡ 并发生成本批所有笔记（内存中，不入库）
        batch_content_results = []
        with ThreadPoolExecutor(max_workers=min(5, batch_size)) as executor:
            batch_futures = {}

            # 提交本批所有生成任务
            for idx in range(batch_start, batch_end):
                combo = selected_combos[idx]
                future = executor.submit(
                    _generate_note_content_only,
                    user_id, source_note_id, source_title, source_content,
                    combo, imitation_url_map, config_data, idx
                )
                batch_futures[future] = idx

            # 收集生成结果
            completed_in_batch = 0
            for future in as_completed(batch_futures):
                try:
                    result = future.result()
                    batch_content_results.append(result)
                    completed_in_batch += 1

                    # 实时更新生成进度（但还没入库）
                    current_total_generated = len(all_generated_results) + completed_in_batch

                    task_instance.update_state(
                        state='PROGRESS',
                        meta={
                            'current': current_total_generated,
                            'total': total_count,
                            'batch_current': completed_in_batch,
                            'batch_total': batch_size,
                            'batch_num': batch_num + 1,
                            'total_batches': total_batches,
                            'batch_generated_items': batch_content_results,  # 本批已生成内容
                            'all_generated_items': all_generated_results,  # 之前已入库内容
                            'progress_percent': int((current_total_generated / total_count) * 100),
                            'message': f'第{batch_num + 1}批: 生成 {completed_in_batch}/{batch_size}',
                            'stage': 'generating'  # 当前阶段：生成中
                        }
                    )

                except Exception as e:
                    idx = batch_futures[future]
                    print(f"⚠️ 任务 {idx} 生成失败: {e}")
                    # 记录失败但继续处理其他任务

        # 2. ⚡ 批量入库（整批完成后一次性保存）
        if batch_content_results:
            print(f"💾 第{batch_num + 1}批生成完成，开始批量入库...")

            # 更新状态：入库中
            task_instance.update_state(
                state='PROGRESS',
                meta={
                    'message': f'第{batch_num + 1}批: 正在入库 {len(batch_content_results)} 条笔记...',
                    'stage': 'saving' ,# 当前阶段：入库中
                    'current': len(all_generated_results),
                    'total': total_count,
                    'progress_percent': int((len(all_generated_results) / total_count) * 100)
                }
            )

            try:
                # 批量保存到数据库
                saved_results = _batch_save_to_db(batch_content_results, batch_num + 1, task_id)
                all_generated_results.extend(saved_results)

                # 3. ⚡ 批次完成大更新
                current_total_saved = len(all_generated_results)
                batch_progress = int(((batch_num + 1) / total_batches) * 100)

                task_instance.update_state(
                    state='PROGRESS',
                    meta={
                        'current': current_total_saved,
                        'total': total_count,
                        'batch_num': batch_num + 1,
                        'total_batches': total_batches,
                        'generated_items': all_generated_results,  # ⚡ 只包含已入库的
                        'progress_percent': batch_progress,
                        'message': f'✅ 第{batch_num + 1}批完成 ({len(saved_results)}条已入库)',
                        'batch_completed': True,
                        'stage': 'completed'  # 当前阶段：批次完成
                    }
                )

                print(f"✅ 第 {batch_num + 1} 批完成，总进度: {batch_progress}%")

            except Exception as e:
                print(f"❌ 第{batch_num + 1}批入库失败: {e}")
                # 更新错误状态，但继续下一批
                task_instance.update_state(
                    state='PROGRESS',
                    meta={
                        'current': len(all_generated_results),
                        'total': total_count,
                        'message': f'❌ 第{batch_num + 1}批入库失败: {str(e)[:100]}',
                        'batch_failed': True,
                        'error': str(e)
                    }
                )
        else:
            print(f"⚠️ 第{batch_num + 1}批没有可入库的内容")

    # 最终完成
    return {
        'current': total_count,
        'total': total_count,
        'generated_items': all_generated_results,
        'status': 'COMPLETED',
        'progress_percent': 100,
        'total_batches': total_batches,
        'batch_size': batch_size,
        'message': f'🎉 所有 {total_count} 条笔记生成完成！'
    }


@celery_app.task(bind=True)
def generate_notes_task_batch(
        self,
        user_id: int,
        source_note_id: str,
        source_title: str,
        source_content: str,
        matrix_data: List[Dict[str, Any]],
        config_data: Dict[str, Any]
):
    """
    ⚡ Celery任务：分批次生成和入库笔记
    """
    try:
        # 1. 准备数据
        imitation_url_map = _fetch_imitation_url_map(matrix_data)

        # 2. 生成组合 (新算法：基于最小数量的唯一随机组合)
        rows = [row['selected_imitations'] for row in matrix_data]
        selected_combos = _generate_shuffled_unique_combinations(rows)
        
        # 忽略 config_data 中的 limit，因为数量由最小组决定
        total_count = len(selected_combos)

        # 批次大小配置
        batch_size = config_data.get('batch_size', 10)
        total_batches = (total_count + batch_size - 1) // batch_size if total_count > 0 else 0

        # 更新初始状态
        self.update_state(
            state='STARTED',
            meta={
                'current': 0,
                'total': total_count,
                'batch_size': batch_size,
                'total_batches': total_batches,
                'generated_items': [],
                'progress_percent': 0,
                'message': f'开始生成 {total_count} 条笔记，分 {total_batches} 批'
            }
        )

        # 3. 执行分批处理
        task_id_val = getattr(self.request, 'id', None) or ""
        return _run_batch_process(
            task_instance=self,
            selected_combos=selected_combos,
            user_id=user_id,
            source_note_id=source_note_id,
            source_title=source_title,
            source_content=source_content,
            imitation_url_map=imitation_url_map,
            config_data=config_data,
            batch_size=batch_size,
            task_id=task_id_val
        )

    except Exception as e:
        # 任务失败时更新状态
        print(f"❌ 任务执行失败: {e}")
        self.update_state(
            state='FAILURE',
            meta={
                'error': str(e),
                'message': '任务执行失败'
            }
        )
        raise
