"""
灯具推荐API接口 V2 - 增强版
提供灯具搜索、智能推荐、室内设计生成等功能
整合RAG系统与豆包图片裂变功能
支持多维度评分、用户偏好、房间标准等增强功能
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query, Body, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from pathlib import Path
import asyncio
import io
import base64
import httpx
from PIL import Image
from datetime import datetime

try:
    from backend.app.config.database import get_db
    from backend.app.core.auth import get_current_active_user
    from backend.app.core.oss_client import oss_client
    from backend.app.models.user import User
    from backend.app.schemas.lighting import (
        FixtureSearchParams,
        FixtureRecommendRequest,
        FixtureItem,
        FixtureItemV2,
        FixtureParameters,
        FixtureSearchResult,
        FixtureRecommendResult,
        FixtureRecommendResultV2,
        InteriorDesignRequest,
        InteriorDesignResult,
        BrandListResult,
        StatisticsResult,
        StatisticsResultV2,
        RoomStandardsResult,
        UserPreferenceUpdate,
        UserPreferenceResult,
        ScoreBreakdown,
        DesignProposalRequest,
        DesignProposalResult
    )
    from backend.app.services.lighting_rag_service import get_lighting_rag_service
    from backend.app.services.lighting_rag_service_v2 import get_lighting_rag_service_v2
    from backend.app.services.interior_design_service import get_interior_design_service
    from backend.app.services.lighting_design_service import get_lighting_design_service
except ModuleNotFoundError:
    from app.config.database import get_db
    from app.core.auth import get_current_active_user
    from app.core.oss_client import oss_client
    from app.models.user import User
    from app.schemas.lighting import (
        FixtureSearchParams,
        FixtureRecommendRequest,
        FixtureItem,
        FixtureItemV2,
        FixtureParameters,
        FixtureSearchResult,
        FixtureRecommendResult,
        FixtureRecommendResultV2,
        InteriorDesignRequest,
        InteriorDesignResult,
        BrandListResult,
        StatisticsResult,
        StatisticsResultV2,
        RoomStandardsResult,
        UserPreferenceUpdate,
        UserPreferenceResult,
        ScoreBreakdown,
        DesignProposalRequest,
        DesignProposalResult
    )
    from app.services.lighting_rag_service import get_lighting_rag_service
    from app.services.lighting_rag_service_v2 import get_lighting_rag_service_v2
    from app.services.interior_design_service import get_interior_design_service
    from app.services.lighting_design_service import get_lighting_design_service

router = APIRouter()


@router.get("/statistics", response_model=StatisticsResultV2, summary="获取系统统计信息")
async def get_statistics():
    """获取灯具产品统计信息"""
    service = get_lighting_rag_service_v2()
    stats = service.get_statistics()
    return StatisticsResultV2(**stats)


@router.get("/statistics/v1", response_model=StatisticsResult, summary="获取系统统计信息(兼容旧版)")
async def get_statistics_v1():
    """获取灯具产品统计信息(兼容旧版)"""
    service = get_lighting_rag_service()
    stats = service.get_statistics()
    return StatisticsResult(**stats)


@router.get("/brands", response_model=BrandListResult, summary="获取所有品牌列表")
async def get_brands():
    """获取所有灯具品牌列表"""
    service = get_lighting_rag_service_v2()
    brands = service.get_all_brands()
    return BrandListResult(brands=brands)


@router.get("/room-standards", response_model=RoomStandardsResult, summary="获取房间照明标准")
async def get_room_standards():
    """获取各房间类型的照明标准参数"""
    service = get_lighting_rag_service_v2()
    standards = service.get_room_standards()
    return RoomStandardsResult(standards=standards)


@router.post("/search", response_model=FixtureSearchResult, summary="搜索灯具产品")
async def search_fixtures(
    params: FixtureSearchParams = Body(...)
):
    """
    根据条件搜索灯具产品
    
    支持关键词搜索和参数筛选:
    - 关键词: 产品型号、品牌名称
    - 参数: 功率、光通量、色温、显色指数
    - 用户ID: 用于个性化排序
    """
    service = get_lighting_rag_service_v2()
    
    results = service.search_products(
        query=params.query,
        min_power=params.min_power,
        max_power=params.max_power,
        min_flux=params.min_flux,
        max_flux=params.max_flux,
        min_cct=params.min_cct,
        max_cct=params.max_cct,
        min_cri=params.min_cri,
        max_cri=params.max_cri,
        brand=params.brand,
        top_k=params.top_k,
        user_id=params.user_id
    )
    
    items = [_convert_to_fixture_item(r) for r in results]
    
    return FixtureSearchResult(
        items=items,
        total=len(items)
    )


@router.get("/product/{product_id}", response_model=FixtureItem, summary="获取产品详情")
async def get_product_detail(product_id: int):
    """获取指定灯具产品的详细信息"""
    service = get_lighting_rag_service_v2()
    result = service.get_product_detail(product_id)
    
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"产品ID {product_id} 不存在"
        )
    
    return _convert_to_fixture_item(result)


@router.post("/recommend", response_model=FixtureRecommendResultV2, summary="智能推荐灯具")
async def recommend_fixtures(
    request: FixtureRecommendRequest = Body(...)
):
    """
    基于用户需求智能推荐灯具 - 增强版
    
    系统会分析用户需求，结合灯具产品数据库，
    提供最匹配的灯具推荐和设计建议
    
    增强功能:
    - 多维度评分系统
    - 房间类型适配
    - 用户偏好学习
    - 匹配原因说明
    """
    service = get_lighting_rag_service_v2()
    
    budget_range = None
    if request.budget_min is not None and request.budget_max is not None:
        budget_range = (request.budget_min, request.budget_max)
    
    result = service.recommend_fixtures(
        user_requirement=request.user_requirement,
        room_type=request.room_type,
        area_sqm=request.area_sqm,
        style_preference=request.style_preference,
        budget_range=budget_range,
        top_k=request.top_k,
        user_id=request.user_id
    )
    
    fixtures = [_convert_to_fixture_item_v2(f) for f in result.get("fixtures", [])]
    
    return FixtureRecommendResultV2(
        user_requirement=result.get("user_requirement", ""),
        room_type=result.get("room_type"),
        area_sqm=result.get("area_sqm"),
        fixtures=fixtures,
        design_suggestion=result.get("design_suggestion"),
        total_count=len(fixtures),
        generated_at=result.get("generated_at", datetime.now().isoformat()),
        search_params=result.get("search_params")
    )


@router.post("/recommend/v1", response_model=FixtureRecommendResult, summary="智能推荐灯具(兼容旧版)")
async def recommend_fixtures_v1(
    request: FixtureRecommendRequest = Body(...)
):
    """智能推荐灯具 - 兼容旧版API"""
    service = get_lighting_rag_service()
    
    budget_range = None
    if request.budget_min is not None and request.budget_max is not None:
        budget_range = (request.budget_min, request.budget_max)
    
    result = service.recommend_fixtures(
        user_requirement=request.user_requirement,
        room_type=request.room_type,
        area_sqm=request.area_sqm,
        style_preference=request.style_preference,
        budget_range=budget_range,
        top_k=request.top_k
    )
    
    fixtures = [_convert_to_fixture_item(f) for f in result.get("fixtures", [])]
    
    return FixtureRecommendResult(
        user_requirement=result.get("user_requirement", ""),
        room_type=result.get("room_type"),
        area_sqm=result.get("area_sqm"),
        fixtures=fixtures,
        design_suggestion=result.get("design_suggestion"),
        total_count=len(fixtures),
        generated_at=result.get("generated_at", datetime.now().isoformat())
    )


@router.post("/user-preference", summary="记录用户选择偏好")
async def record_user_preference(
    request: UserPreferenceUpdate = Body(...)
):
    """
    记录用户选择的灯具偏好
    
    用于个性化推荐，系统会学习用户的品牌偏好、价格范围等
    """
    service = get_lighting_rag_service_v2()
    
    service.record_user_selection(
        user_id=request.user_id,
        product_id=request.product_id,
        room_type=request.room_type,
        style_preference=request.style_preference
    )
    
    return {"success": True, "message": "偏好记录成功"}


@router.get("/user-preference/{user_id}", response_model=UserPreferenceResult, summary="获取用户偏好")
async def get_user_preference(user_id: int):
    """获取用户的偏好设置"""
    service = get_lighting_rag_service_v2()
    prefs = service.preference_manager.get_preferences(user_id)
    
    return UserPreferenceResult(
        user_id=user_id,
        preferred_brands=prefs.get("preferred_brands", []),
        preferred_styles=prefs.get("preferred_styles", []),
        price_range=prefs.get("price_range"),
        frequent_room_types=prefs.get("frequent_room_types", [])
    )


@router.post("/interior-design", response_model=InteriorDesignResult, summary="生成室内灯光设计")
async def generate_interior_design(
    request: InteriorDesignRequest = Body(...),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    生成室内灯光设计方案
    
    完整流程:
    1. 分析用户需求
    2. 推荐合适的灯具
    3. 生成室内设计效果图
    
    此接口整合了RAG灯具推荐和豆包图片裂变功能
    """
    design_service = get_interior_design_service()
    
    result = await design_service.generate_design(
        user_requirement=request.user_requirement,
        room_type=request.room_type,
        area_sqm=request.area_sqm,
        style_preference=request.style_preference,
        selected_fixtures=request.selected_fixtures,
        reference_image_url=request.reference_image_url,
        top_k=5
    )
    
    fixtures = [_convert_to_fixture_item(f) for f in result.get("recommended_fixtures", [])]
    
    generated_image_url = None
    generated_images = result.get("generated_images", [])
    if generated_images:
        generated_image_url = generated_images[0].get("oss_url") or generated_images[0].get("original_url")
    
    return InteriorDesignResult(
        user_requirement=result.get("user_requirement", ""),
        room_type=result.get("room_type"),
        area_sqm=result.get("area_sqm"),
        style_preference=result.get("style_preference"),
        recommended_fixtures=fixtures,
        design_suggestion=result.get("design_suggestion"),
        generated_image_url=generated_image_url,
        status=result.get("status", "pending"),
        error_message=result.get("error_message"),
        created_at=result.get("created_at", datetime.now().isoformat())
    )


@router.post("/generate-image", summary="生成室内设计效果图")
async def generate_design_image(
    user_requirement: str = Body(..., embed=True),
    room_type: Optional[str] = Body(None, embed=True),
    fixture_ids: Optional[List[int]] = Body(None, embed=True),
    reference_image_url: Optional[str] = Body(None, embed=True),
    current_user: User = Depends(get_current_active_user)
):
    """
    生成室内设计效果图
    
    接收用户需求和灯具推荐清单，调用AI模型生成室内灯光设计效果图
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
            "fixtures": [_convert_to_fixture_item(f) for f in result.get("fixtures", [])],
            "message": result.get("message", "效果图生成成功") if result.get("success") else result.get("error_message", "生成失败")
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"效果图生成失败: {str(e)}"
        )


@router.post("/doubao-design", summary="豆包图片裂变-室内设计生成")
async def doubao_design_generate(
    user_requirement: str = Body(..., embed=True),
    reference_image_url: str = Body(..., embed=True),
    fixture_ids: Optional[List[int]] = Body(None, embed=True),
    room_type: Optional[str] = Body(None, embed=True),
    style_preference: Optional[str] = Body(None, embed=True),
    current_user: User = Depends(get_current_active_user)
):
    """
    豆包图片裂变功能 - 室内设计生成
    
    改造后的豆包图片裂变接口，支持:
    - 接收用户需求信息
    - 接收RAG系统输出的灯具推荐清单
    - 生成符合用户需求的室内灯光设计效果图
    
    这是核心业务流程的最后一环，实现从用户需求到设计效果图的完整转化
    """
    design_service = get_interior_design_service()
    
    result = await design_service.generate_from_doubao(
        user_requirement=user_requirement,
        reference_image_url=reference_image_url,
        fixture_ids=fixture_ids,
        room_type=room_type
    )
    
    return {
        "success": result.get("success", False),
        "data": {
            "fixtures": [_convert_to_fixture_item(f) for f in result.get("fixtures", [])],
            "generated_images": result.get("generated_images", []),
            "message": result.get("message", ""),
            "error": result.get("error_message")
        }
    }


def _convert_to_fixture_item(result: Dict[str, Any]) -> FixtureItem:
    """将字典结果转换为FixtureItem"""
    params = result.get("parameters", {})
    parameters = FixtureParameters(
        power_w=params.get("power_w"),
        flux_lm=params.get("flux_lm"),
        cct_k=params.get("cct_k"),
        cri_ra=params.get("cri_ra"),
        beam_angle=params.get("beam_angle")
    )
    
    return FixtureItem(
        id=result.get("id", 0),
        product_model=result.get("product_model", ""),
        product_code=result.get("product_code"),
        brand=result.get("brand", ""),
        parameters=parameters,
        image_url=result.get("image_url"),
        source_folder=result.get("source_folder")
    )


def _convert_to_fixture_item_v2(result: Dict[str, Any]) -> FixtureItemV2:
    """将字典结果转换为FixtureItemV2"""
    params = result.get("parameters", {})
    parameters = FixtureParameters(
        power_w=params.get("power_w"),
        flux_lm=params.get("flux_lm"),
        cct_k=params.get("cct_k"),
        cri_ra=params.get("cri_ra"),
        beam_angle=params.get("beam_angle")
    )
    
    score_breakdown = None
    if result.get("score_breakdown"):
        sb = result["score_breakdown"]
        score_breakdown = ScoreBreakdown(
            param_match=sb.get("param_match", 0),
            semantic_similarity=sb.get("semantic_similarity", 0),
            room_suitability=sb.get("room_suitability", 0),
            brand_preference=sb.get("brand_preference", 0),
            price_fit=sb.get("price_fit", 0),
            completeness=sb.get("completeness", 0)
        )
    
    return FixtureItemV2(
        id=result.get("id", 0),
        product_model=result.get("product_model", ""),
        product_code=result.get("product_code"),
        brand=result.get("brand", ""),
        parameters=parameters,
        image_url=result.get("image_url"),
        source_folder=result.get("source_folder"),
        score=result.get("score"),
        score_breakdown=score_breakdown,
        match_reasons=result.get("match_reasons")
    )


@router.post("/design-proposal", response_model=DesignProposalResult, summary="生成完整设计方案")
async def generate_design_proposal(
    request: DesignProposalRequest = Body(...)
):
    """
    生成完整的灯光设计方案
    
    完整流程:
    1. 检索相关设计标准文档
    2. 生成初步设计方案（各区域参数范围）
    3. 按区域检索匹配的灯具产品
    4. 生成最终设计方案（含预算分析）
    
    请求格式:
    {
        "名称": "项目名称",
        "功能区域": [
            {"区域名称": "开放式办公区", "面积": 120, "高度": 5},
            {"区域名称": "会议室", "面积": 30, "高度": 3}
        ],
        "需求": [
            "现代简约风格",
            "确保办公照度达标",
            "预算控制在3.5万元以内"
        ],
        "top_k": 3
    }
    """
    design_service = get_lighting_design_service()
    
    requirement_dict = {
        "名称": request.名称,
        "功能区域": [region.dict() for region in request.功能区域],
        "需求": request.需求
    }
    
    result = design_service.generate_design_proposal(requirement_dict, top_k=request.top_k)
    
    return DesignProposalResult(
        design_id=result.get("design_id", ""),
        user_requirement=result.get("user_requirement", {}),
        preliminary_design=result.get("preliminary_design", {}),
        fixtures_by_region=result.get("fixtures_by_region", {}),
        final_design=result.get("final_design", {}),
        total_budget=result.get("total_budget", 0),
        generated_at=result.get("generated_at", datetime.now().isoformat())
    )


@router.post("/design-proposal/raw", summary="生成完整设计方案(原始JSON输入)")
async def generate_design_proposal_raw(
    requirement: Dict[str, Any] = Body(...)
):
    """
    生成完整的灯光设计方案 - 原始JSON输入
    
    支持直接传入JSON格式的用户需求，与notebook中的使用方式一致
    
    请求格式:
    {
        "名称": "",
        "功能区域": [
            {"区域名称": "开放式办公区", "面积": 120, "高度": 5},
            {"区域名称": "会议室", "面积": 30, "高度": 3}
        ],
        "需求": [
            "现代简约风格，符合科技公司年轻化定位",
            "确保办公照度达标",
            "预算控制在3.5万元以内"
        ]
    }
    """
    design_service = get_lighting_design_service()
    
    result = design_service.generate_design_proposal(requirement, top_k=3)
    
    return result


import os
import json
import uuid
import urllib.request

DESIGN_RESULTS_DIR = os.path.abspath(os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))), 
    "design_results"
))

os.makedirs(DESIGN_RESULTS_DIR, exist_ok=True)


@router.post("/design-scheme/save", summary="保存设计方案")
async def save_design_scheme(
    final_design: Dict[str, Any] = Body(..., description="最终设计方案"),
    current_user: User = Depends(get_current_active_user)
):
    """
    保存设计方案到本地文件
    
    设计方案会保存为JSON文件，供室内设计生成页面使用
    """
    scheme_id = str(uuid.uuid4())
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = f"{timestamp}_design_result.json"
    filepath = os.path.join(DESIGN_RESULTS_DIR, filename)
    
    scheme_data = {
        "id": scheme_id,
        "user_id": current_user.id,
        "created_at": datetime.now().isoformat(),
        "final_design": final_design
    }
    
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(scheme_data, f, ensure_ascii=False, indent=2)
    
    return {
        "success": True,
        "scheme_id": scheme_id,
        "filename": filename,
        "message": "设计方案保存成功"
    }


@router.get("/design-scheme/list", summary="获取设计方案列表")
async def list_design_schemes(
    current_user: User = Depends(get_current_active_user)
):
    """
    获取当前用户保存的设计方案列表
    """
    schemes = []
    
    if os.path.exists(DESIGN_RESULTS_DIR):
        for filename in sorted(os.listdir(DESIGN_RESULTS_DIR), reverse=True):
            if filename.endswith("_design_result.json"):
                filepath = os.path.join(DESIGN_RESULTS_DIR, filename)
                try:
                    with open(filepath, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    
                    final_design = data.get("final_design", {})
                    design_scheme = final_design.get("最终设计方案", {})
                    
                    region_count = len([k for k in design_scheme.keys() if k != "项目总预算（元）"])
                    total_budget = design_scheme.get("项目总预算（元）", 0)
                    
                    fixture_images = []
                    for region_name, region_data in design_scheme.items():
                        if region_name != "项目总预算（元）" and isinstance(region_data, dict):
                            for fixture in region_data.get("推荐灯具", []):
                                file_id = fixture.get("file_id", "")
                                if file_id:
                                    img_url = f"/luminaire-images/{file_id}/{file_id}灯具图片.jpg"
                                    if img_url not in fixture_images:
                                        fixture_images.append(img_url)
                    
                    schemes.append({
                        "id": data.get("id", filename),
                        "filename": filename,
                        "created_at": data.get("created_at", "") or data.get("timestamp", ""),
                        "region_count": region_count,
                        "total_budget": total_budget,
                        "fixture_images": fixture_images[:4]
                    })
                except Exception as e:
                    print(f"读取设计方案文件失败: {filename}, {e}")
                    continue
    
    return {
        "success": True,
        "schemes": schemes
    }


@router.get("/design-scheme/{filename}", summary="获取设计方案详情")
async def get_design_scheme(
    filename: str,
    current_user: User = Depends(get_current_active_user)
):
    """
    获取指定设计方案的详细内容
    """
    filepath = os.path.join(DESIGN_RESULTS_DIR, filename)
    
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="设计方案不存在")
    
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    final_design = data.get("final_design", {})
    design_scheme = final_design.get("最终设计方案", {})
    
    for region_name, region_data in design_scheme.items():
        if region_name != "项目总预算（元）" and isinstance(region_data, dict):
            for fixture in region_data.get("推荐灯具", []):
                file_id = fixture.get("file_id", "")
                if file_id and not fixture.get("image_url"):
                    fixture["image_url"] = f"/luminaire-images/{file_id}/{file_id}灯具图片.jpg"
    
    data["final_design"] = {"最终设计方案": design_scheme}
    
    return {
        "success": True,
        "data": data
    }


@router.post("/design-image/download", summary="下载生成的效果图")
async def download_design_image(
    image_url: str = Body(..., embed=True, description="图片URL"),
    scheme_id: str = Body(None, embed=True, description="关联的设计方案ID"),
    region_name: str = Body(None, embed=True, description="区域名称"),
    current_user: User = Depends(get_current_active_user)
):
    """
    下载豆包生成的效果图到本地 design_results 目录
    """
    try:
        req = urllib.request.Request(
            image_url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Referer": "https://www.doubao.com/"
            }
        )
        
        with urllib.request.urlopen(req, timeout=30) as resp:
            image_data = resp.read()
            content_type = resp.headers.get("Content-Type", "image/png")
        
        ext = ".png"
        if "jpeg" in content_type or "jpg" in content_type:
            ext = ".jpg"
        elif "webp" in content_type:
            ext = ".webp"
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        region_suffix = f"_{region_name}" if region_name else ""
        scheme_suffix = f"_{scheme_id[:8]}" if scheme_id else ""
        filename = f"design{region_suffix}{scheme_suffix}_{timestamp}{ext}"
        
        filepath = os.path.join(DESIGN_RESULTS_DIR, filename)
        
        with open(filepath, "wb") as f:
            f.write(image_data)
        
        return {
            "success": True,
            "filename": filename,
            "filepath": filepath,
            "file_size": len(image_data),
            "message": "图片下载成功"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"图片下载失败: {str(e)}")


@router.get("/design-image/list", summary="获取已下载的效果图列表")
async def list_design_images(
    current_user: User = Depends(get_current_active_user)
):
    """
    获取 design_results 目录下已下载的效果图列表
    """
    images = []
    
    if os.path.exists(DESIGN_RESULTS_DIR):
        for filename in sorted(os.listdir(DESIGN_RESULTS_DIR), reverse=True):
            if filename.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
                filepath = os.path.join(DESIGN_RESULTS_DIR, filename)
                stat = os.stat(filepath)
                images.append({
                    "filename": filename,
                    "file_size": stat.st_size,
                    "created_at": datetime.fromtimestamp(stat.st_ctime).isoformat(),
                    "url": f"/design_results/{filename}"
                })
    
    return {
        "success": True,
        "images": images
    }


@router.post("/generate-prompt", summary="生成豆包提示词")
async def generate_doubao_prompt(
    design_data: Dict[str, Any] = Body(..., description="完整设计方案数据")
):
    """
    根据设计方案生成豆包生图提示词
    直接返回完整JSON格式的设计方案
    """
    import json
    
    prompt = f"""帮我生成室内灯光设计效果图，设计方案如下（JSON格式）：

{json.dumps(design_data, ensure_ascii=False, indent=2)}

请根据以上设计方案中的推荐灯具和设计理念，生成专业的室内灯光设计效果图。灯具图片已一并提供，请在设计中参考这些灯具的外观和参数。"""
    
    return {
        "success": True,
        "prompt": prompt
    }


DOUBAO_API_KEY = "3eb64809-ccef-4bf7-9440-b6215fd3cd71"
DOUBAO_IMAGE_API = "https://ark.cn-beijing.volces.com/api/v3/images/generations"
DOUBAO_MODEL = "doubao-seedream-4-5-251128"


@router.post("/doubao/image-generate", summary="豆包图生图API")
async def doubao_image_generate(
    prompt: str = Body(..., description="生图提示词"),
    image_urls: Optional[List[str]] = Body(None, description="参考图片URL列表（支持多图）"),
    size: str = Body("2K", description="图片尺寸: 1K, 2K, 4K"),
    watermark: bool = Body(True, description="是否添加水印"),
    current_user: User = Depends(get_current_active_user)
):
    """
    调用豆包图生图API
    
    支持多种模式：
    1. 文生图：只提供prompt
    2. 图文生图：提供prompt + 单张图片
    3. 多图融合：提供prompt + 多张图片，融合风格和元素
    
    返回生成的图片URL（永久存储在OSS）
    """
    try:
        payload = {
            "model": DOUBAO_MODEL,
            "prompt": prompt,
            "sequential_image_generation": "disabled",
            "response_format": "url",
            "size": size,
            "stream": False,
            "watermark": watermark
        }
        
        if image_urls and len(image_urls) > 0:
            processed_urls = []
            for img_url in image_urls:
                if img_url.startswith("/luminaire-images"):
                    processed_urls.append(f"http://localhost:8000{img_url}")
                else:
                    processed_urls.append(img_url)
            
            if len(processed_urls) == 1:
                payload["image"] = processed_urls[0]
            else:
                payload["image"] = processed_urls
        
        timeout = httpx.Timeout(180.0, connect=10.0, read=180.0)
        
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                DOUBAO_IMAGE_API,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {DOUBAO_API_KEY}"
                },
                json=payload
            )
            
            if response.status_code != 200:
                error_detail = response.text
                try:
                    error_json = response.json()
                    error_detail = error_json.get("error", {}).get("message", error_detail)
                except:
                    pass
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"豆包API调用失败: {error_detail}"
                )
            
            result = response.json()
            
            if "data" in result and len(result["data"]) > 0:
                generated_urls = []
                oss_urls = []
                
                for item in result["data"]:
                    url = item.get("url") or item.get("b64_json")
                    if url:
                        generated_urls.append(url)
                        
                        if url.startswith("http"):
                            try:
                                download_headers = {
                                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                                    "Referer": "https://www.doubao.com/",
                                }
                                download_resp = await client.get(url, headers=download_headers)
                                download_resp.raise_for_status()
                                img_bytes = download_resp.content
                                
                                if len(img_bytes) > 1024:
                                    success, file_path, _ = await asyncio.to_thread(
                                        oss_client.upload_image_bytes_with_thumbnail,
                                        img_bytes,
                                        "image/png",
                                        "interior_design/"
                                    )
                                    
                                    if success:
                                        oss_url = oss_client.get_file_url(file_path)
                                        oss_urls.append(oss_url)
                                        print(f"图片已上传到OSS: {oss_url}")
                                    else:
                                        print(f"OSS上传失败，使用原始URL")
                                        oss_urls.append(url)
                                else:
                                    print(f"下载的图片内容过小: {len(img_bytes)} bytes")
                                    oss_urls.append(url)
                            except Exception as e:
                                print(f"下载或上传图片失败: {e}")
                                oss_urls.append(url)
                        else:
                            oss_urls.append(url)
                
                final_urls = oss_urls if oss_urls else generated_urls
                
                return {
                    "success": True,
                    "image_urls": final_urls,
                    "image_url": final_urls[0] if final_urls else None,
                    "model": DOUBAO_MODEL,
                    "created_at": datetime.now().isoformat()
                }
            else:
                raise HTTPException(
                    status_code=500,
                    detail="豆包API返回数据格式异常"
                )
                
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="豆包API请求超时")
    except httpx.RequestError as e:
        raise HTTPException(status_code=502, detail=f"豆包API请求失败: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成失败: {str(e)}")


@router.post("/doubao/chat-generate", summary="豆包对话式生图API")
async def doubao_chat_generate(
    messages: List[Dict[str, Any]] = Body(..., description="对话消息列表"),
    images: Optional[List[str]] = Body(None, description="图片URL或base64列表（支持多图融合）"),
    current_user: User = Depends(get_current_active_user)
):
    """
    豆包对话式生图API
    
    支持多种模式：
    1. 文生图：只提供prompt
    2. 图文生图：提供prompt + 单张图片
    3. 多图融合：提供prompt + 多张图片，融合风格和元素
    
    messages格式:
    [
        {"role": "user", "content": "生成一个现代简约风格的会议室"}
    ]
    
    images: 图片URL或base64列表（可选，支持多张图片）
    
    返回生成的图片URL（永久存储在OSS）
    """
    
    try:
        last_message = messages[-1] if messages else {}
        prompt = last_message.get("content", "")
        
        if not prompt:
            raise HTTPException(status_code=400, detail="提示词不能为空")
        
        image_data_for_doubao = []
        
        if images and len(images) > 0:
            for img in images:
                if img.startswith("data:image"):
                    image_data_for_doubao.append(img)
                elif img.startswith("http"):
                    image_data_for_doubao.append(img)
                elif img.startswith("/luminaire-images"):
                    image_base_dir = Path(__file__).parent.parent.parent.parent.parent / "灯具图片和配光曲线图"
                    file_id = img.split("/")[-2] if "/" in img else ""
                    img_filename = img.split("/")[-1] if "/" in img else ""
                    
                    if file_id and img_filename:
                        local_path = image_base_dir / file_id / img_filename
                        if local_path.exists():
                            with open(local_path, "rb") as f:
                                img_data = f.read()
                            img_base64 = base64.b64encode(img_data).decode("utf-8")
                            image_data_for_doubao.append(f"data:image/jpeg;base64,{img_base64}")
        
        payload = {
            "model": DOUBAO_MODEL,
            "prompt": prompt,
            "sequential_image_generation": "disabled",
            "response_format": "url",
            "size": "2K",
            "stream": False,
            "watermark": True
        }
        
        if image_data_for_doubao:
            if len(image_data_for_doubao) == 1:
                payload["image"] = image_data_for_doubao[0]
            else:
                payload["image"] = image_data_for_doubao
        
        timeout = httpx.Timeout(180.0, connect=10.0, read=180.0)
        
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                DOUBAO_IMAGE_API,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {DOUBAO_API_KEY}"
                },
                json=payload
            )
            
            if response.status_code != 200:
                error_detail = response.text
                try:
                    error_json = response.json()
                    error_detail = error_json.get("error", {}).get("message", error_detail)
                except:
                    pass
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"豆包API调用失败: {error_detail}"
                )
            
            result = response.json()
            
            if "data" in result and len(result["data"]) > 0:
                generated_urls = []
                oss_urls = []
                
                for item in result["data"]:
                    url = item.get("url") or item.get("b64_json")
                    if url:
                        generated_urls.append(url)
                        
                        if url.startswith("http"):
                            try:
                                download_headers = {
                                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                                    "Referer": "https://www.doubao.com/",
                                }
                                download_resp = await client.get(url, headers=download_headers)
                                download_resp.raise_for_status()
                                img_bytes = download_resp.content
                                
                                if len(img_bytes) > 1024:
                                    success, file_path, _ = await asyncio.to_thread(
                                        oss_client.upload_image_bytes_with_thumbnail,
                                        img_bytes,
                                        "image/png",
                                        "interior_design/"
                                    )
                                    
                                    if success:
                                        oss_url = oss_client.get_file_url(file_path)
                                        oss_urls.append(oss_url)
                                        print(f"图片已上传到OSS: {oss_url}")
                                    else:
                                        print(f"OSS上传失败，使用原始URL")
                                        oss_urls.append(url)
                                else:
                                    print(f"下载的图片内容过小: {len(img_bytes)} bytes")
                                    oss_urls.append(url)
                            except Exception as e:
                                print(f"下载或上传图片失败: {e}")
                                oss_urls.append(url)
                        else:
                            oss_urls.append(url)
                
                final_urls = oss_urls if oss_urls else generated_urls
                
                return {
                    "success": True,
                    "image_urls": final_urls,
                    "image_url": final_urls[0] if final_urls else None,
                    "model": DOUBAO_MODEL,
                    "created_at": datetime.now().isoformat(),
                    "message": "图片生成成功"
                }
            else:
                raise HTTPException(
                    status_code=500,
                    detail="豆包API返回数据格式异常"
                )
                
    except HTTPException:
        raise
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="豆包API请求超时")
    except httpx.RequestError as e:
        raise HTTPException(status_code=502, detail=f"豆包API请求失败: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成失败: {str(e)}")
