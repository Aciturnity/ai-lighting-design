"""
灯具智能推荐API接口
按照light_design_RAG_system-lml(1).ipynb的步骤实现
包含完整的4步设计流程和豆包图片生成功能
"""

from fastapi import APIRouter, HTTPException, status, Body
from fastapi.responses import StreamingResponse, FileResponse
from typing import List, Optional, Dict, Any
from pydantic import BaseModel
import json
import asyncio
import os
from datetime import datetime

try:
    from backend.app.services.lighting_intelligent_service import get_lighting_intelligent_service
    from backend.app.services.interior_design_service import get_interior_design_service
except ModuleNotFoundError:
    from app.services.lighting_intelligent_service import get_lighting_intelligent_service
    from app.services.interior_design_service import get_interior_design_service

router = APIRouter()


class GenerateTableRequest(BaseModel):
    final_design: Dict[str, Any]


@router.post("/table/generate", summary="生成设计方案表格")
async def generate_design_table(request: GenerateTableRequest):
    """
    根据最终设计方案生成表格图片
    """
    service = get_lighting_intelligent_service()
    
    table_path = service.generate_design_table(request.final_design)
    
    if table_path and os.path.exists(table_path):
        return {
            "success": True,
            "table_path": table_path,
            "message": "表格生成成功"
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="表格生成失败"
        )


@router.get("/table/download/{filename}", summary="下载表格图片")
async def download_table(filename: str):
    """
    下载生成的表格图片
    """
    possible_paths = [
        os.path.abspath(os.path.join("design_results", filename)),
        os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))), "design_results", filename),
    ]
    
    file_path = None
    for path in possible_paths:
        if os.path.exists(path):
            file_path = path
            break
    
    if not file_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"文件不存在: {filename}"
        )
    
    return FileResponse(
        file_path,
        media_type="image/png",
        filename=filename
    )


@router.post("/workflow/stream", summary="流式输出设计流程")
async def design_workflow_stream(
    requirement: Dict[str, Any] = Body(...)
):
    """
    流式输出灯光设计流程（分步骤输出详细日志）
    requirement应包含：
    - 功能区域: 区域列表
    - 需求: 需求列表
    - 每区域推荐灯具数量: 可选，默认为1
    """
    service = get_lighting_intelligent_service()
    
    async def generate():
        for output in service.run_design_workflow(requirement):
            yield f"data: {json.dumps({'output': output}, ensure_ascii=False)}\n\n"
        
        yield f"data: {json.dumps({'done': True}, ensure_ascii=False)}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.post("/workflow/sync", summary="同步执行设计流程")
async def design_workflow_sync(
    requirement: Dict[str, Any] = Body(...)
):
    """
    同步执行灯光设计流程（返回完整结果）
    requirement应包含：
    - 功能区域: 区域列表
    - 需求: 需求列表
    - 每区域推荐灯具数量: 可选，默认为1
    """
    service = get_lighting_intelligent_service()
    result = service.run_design_workflow_sync(requirement)
    return result


@router.post("/fixtures/search", summary="搜索灯具产品")
async def search_fixtures(
    min_power: Optional[float] = Body(None),
    max_power: Optional[float] = Body(None),
    min_flux: Optional[float] = Body(None),
    max_flux: Optional[float] = Body(None),
    min_cct: Optional[float] = Body(None),
    max_cct: Optional[float] = Body(None),
    min_cri: Optional[float] = Body(None),
    max_cri: Optional[float] = Body(None),
    light_source: Optional[str] = Body(None),
    installation_method: Optional[str] = Body(None),
    top_k: int = Body(10)
):
    """
    按参数搜索灯具产品
    """
    service = get_lighting_intelligent_service()
    
    result = service.search_fixtures_by_params(
        min_power=min_power,
        max_power=max_power,
        min_flux=min_flux,
        max_flux=max_flux,
        min_cct=min_cct,
        max_cct=max_cct,
        min_cri=min_cri,
        max_cri=max_cri,
        light_source=light_source,
        installation_method=installation_method,
        top_k=top_k
    )
    
    return {
        "fixtures": result.get("fixtures", []),
        "total_count": result.get("total_count", 0),
        "sampled_count": result.get("sampled_count", 0)
    }


@router.post("/standards/search", summary="检索设计标准")
async def search_design_standards(
    query: str = Body(..., embed=True),
    top_k: int = Body(5, embed=True)
):
    """
    检索设计标准文档
    """
    service = get_lighting_intelligent_service()
    
    results = service.retrieve_design_standards(query, top_k)
    
    return {
        "query": query,
        "results": results,
        "total": len(results)
    }


@router.post("/generate-image", summary="生成室内设计效果图")
async def generate_design_image(
    user_requirement: str = Body(..., embed=True),
    room_type: Optional[str] = Body(None, embed=True),
    fixture_ids: Optional[List[int]] = Body(None, embed=True),
    reference_image_url: Optional[str] = Body(None, embed=True)
):
    """
    生成室内设计效果图
    """
    design_service = get_interior_design_service()
    
    try:
        result = await design_service.generate_from_doubao(
            user_requirement=user_requirement,
            reference_image_url=reference_image_url,
            fixture_ids=fixture_ids,
            room_type=room_type
        )
        
        generated_images = result.get("generated_images", [])
        image_url = None
        if generated_images:
            image_url = generated_images[0].get("oss_url") or generated_images[0].get("original_url")
        
        return {
            "success": result.get("success", False),
            "image_url": image_url,
            "fixtures": result.get("fixtures", []),
            "message": result.get("message", "效果图生成成功") if result.get("success") else result.get("error_message", "生成失败")
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"效果图生成失败: {str(e)}"
        )


@router.get("/statistics", summary="获取系统统计信息")
async def get_statistics():
    """获取灯具产品统计信息"""
    service = get_lighting_intelligent_service()
    
    return {
        "total_products": len(service.products_data),
        "total_design_docs": len(service.design_documents),
        "fixture_index_size": service.fixture_index.ntotal if service.fixture_index else 0,
        "design_index_size": service.design_index.ntotal if service.design_index else 0,
        "embeddings_loaded": service.embeddings is not None,
        "llm_loaded": service.llm is not None,
        "llm_model": service.llm_model,
        "llm_base_url": service.llm_base_url
    }


@router.post("/reload", summary="重新加载服务")
async def reload_service():
    """强制重新加载服务"""
    service = get_lighting_intelligent_service(force_reload=True)
    return {
        "success": True,
        "message": "服务重新加载完成",
        "total_products": len(service.products_data),
        "llm_loaded": service.llm is not None
    }
