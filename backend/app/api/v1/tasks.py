import asyncio
import json
from typing import Any

from fastapi import APIRouter, Request, Depends
from fastapi.responses import StreamingResponse
from celery.result import AsyncResult

try:
    from backend.app.core.celery_app import celery_app
    from backend.app.core.auth import get_current_active_user
except ModuleNotFoundError:
    from app.core.celery_app import celery_app
    from app.core.auth import get_current_active_user

router = APIRouter()

@router.get("/{task_id}/stream")
async def stream_task_progress(
    task_id: str,
    request: Request,
    # current_user: Any = Depends(get_current_active_user) # SSE通常带token比较麻烦，可以通过query param带token或者暂时放开，这里暂且放开或假设cookie中有token
):
    """
    实时推送任务进度 (SSE)
    """
    async def event_generator():
        last_status = None
        last_generated_count = 0
        
        # 初始连接发送一条消息
        yield f"data: {json.dumps({'status': 'CONNECTED', 'message': '连接成功'})}\n\n"

        while True:
            if await request.is_disconnected():
                break

            try:
                task_result = AsyncResult(task_id, app=celery_app)
                state = task_result.state
                info = task_result.info or {}

                # 构建当前状态数据
                current_data = {
                    "state": state,
                    "progress": info.get("progress_percent", 0),
                    "current": info.get("current", 0),
                    "total": info.get("total", 0),
                    "message": info.get("message", ""),
                    "stage": info.get("stage", ""),
                    "batch_num": info.get("batch_num", 0),
                    "new_items": []
                }
                
                # 检查是否有新生成的项目
                all_items = info.get("generated_items", [])
                if all_items and len(all_items) > last_generated_count:
                    # 提取新增的部分
                    new_items = all_items[last_generated_count:]
                    current_data["new_items"] = new_items
                    last_generated_count = len(all_items)

                # 发送数据
                yield f"data: {json.dumps(current_data)}\n\n"

                if state in ["SUCCESS", "FAILURE", "REVOKED"]:
                    # 任务结束，发送最后一次状态后退出循环
                    if state == "SUCCESS":
                        yield f"data: {json.dumps({'state': 'FINISHED', 'progress': 100, 'message': '任务完成'})}\n\n"
                    break
                
                # 控制轮询频率
                await asyncio.sleep(0.8)
                
            except Exception as e:
                yield f"data: {json.dumps({'error': str(e)})}\n\n"
                await asyncio.sleep(1)

    return StreamingResponse(event_generator(), media_type="text/event-stream")
