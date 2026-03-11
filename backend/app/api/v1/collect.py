"""
灯具数据采集API接口
提供从外部数据源采集灯具产品信息的功能
包含网页爬虫、PDF解析、LLM数据提取、CLIP图像分类
"""

from fastapi import APIRouter, HTTPException, status, Query
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
import asyncio
import os
from pathlib import Path

try:
    from backend.app.services.data_collect_service import get_data_collect_service
except ModuleNotFoundError:
    from app.services.data_collect_service import get_data_collect_service

router = APIRouter()


class DirectoryInfo(BaseModel):
    name: str
    path: str
    is_dir: bool
    size: Optional[int] = None


class DirectoryListResponse(BaseModel):
    current_path: str
    parent_path: Optional[str]
    directories: List[DirectoryInfo]


@router.get("/browse", response_model=DirectoryListResponse, summary="浏览服务器目录")
async def browse_directory(
    path: str = Query("", description="要浏览的目录路径，为空则显示根目录")
):
    try:
        if not path:
            drives = []
            if os.name == 'nt':
                import string
                for letter in string.ascii_uppercase:
                    drive = f"{letter}:\\"
                    if os.path.exists(drive):
                        drives.append(DirectoryInfo(name=drive, path=drive, is_dir=True))
            else:
                drives.append(DirectoryInfo(name="root", path="/", is_dir=True))
            return DirectoryListResponse(current_path="", parent_path=None, directories=drives)
        
        if not os.path.exists(path):
            raise HTTPException(status_code=404, detail=f"目录不存在: {path}")
        
        if not os.path.isdir(path):
            raise HTTPException(status_code=400, detail=f"路径不是目录: {path}")
        
        items = []
        for item in os.listdir(path):
            item_path = os.path.join(path, item)
            is_dir = os.path.isdir(item_path)
            size = None
            if not is_dir:
                try:
                    size = os.path.getsize(item_path)
                except:
                    pass
            items.append(DirectoryInfo(
                name=item,
                path=item_path,
                is_dir=is_dir,
                size=size
            ))
        
        items.sort(key=lambda x: (not x.is_dir, x.name.lower()))
        
        parent = str(Path(path).parent) if path and path != str(Path(path).parent) else None
        
        return DirectoryListResponse(
            current_path=path,
            parent_path=parent,
            directories=items
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"浏览目录失败: {str(e)}")


class SpiderConfig(BaseModel):
    source_url: str = Field("https://luminaires.dialux.com/zh", description="数据源URL")
    brand: Optional[str] = Field(None, description="采集品牌")
    max_pages: int = Field(10, description="最大页数")
    content_types: List[str] = Field(default=["productInfo", "images", "pdf"], description="采集内容类型")
    output_dir: Optional[str] = Field(None, description="输出目录")


class PdfConfig(BaseModel):
    pdf_dir: str = Field("", description="PDF文件目录")
    output_dir: str = Field("", description="输出目录")
    api_token: str = Field("", description="MinerU API Token")
    options: List[str] = Field(default=["is_ocr", "enable_formula", "enable_table"], description="解析选项")
    language: str = Field("ch", description="文档语言")


class ExtractConfig(BaseModel):
    md_dir: str = Field("", description="Markdown文件目录")
    output_dir: str = Field("", description="输出目录")
    model: str = Field("gpt-4o-mini", description="LLM模型")
    api_key: str = Field("", description="API Key")
    api_base: Optional[str] = Field(None, description="API Base URL")
    fields: List[str] = Field(default=["product_model", "brand", "power", "flux", "cct", "cri"], description="提取字段")


class ClassifyConfig(BaseModel):
    image_dir: str = Field("", description="图像目录")
    output_dir: str = Field("", description="输出目录")
    model: str = Field("openai/clip-vit-base-patch32", description="CLIP模型")
    confidence_threshold: float = Field(0.5, description="置信度阈值")


class SpiderStatus(BaseModel):
    total_products: int
    current_page: int
    success_count: int
    fail_count: int
    progress: float


class PdfStatus(BaseModel):
    total_files: int
    processed: int
    success: int
    failed: int
    progress: float
    current_file: str


class ExtractStatus(BaseModel):
    total_files: int
    processed: int
    success: int
    failed: int
    progress: float


class ClassifyStatus(BaseModel):
    total_images: int
    processed: int
    product_images: int
    curve_images: int
    progress: float


class CollectStatus(BaseModel):
    spider_running: bool
    pdf_running: bool
    extract_running: bool
    classify_running: bool
    spider: SpiderStatus
    pdf: PdfStatus
    extract: ExtractStatus
    classify: ClassifyStatus


class CollectLog(BaseModel):
    time: str
    message: str
    type: str


class CollectResult(BaseModel):
    status: CollectStatus
    logs: List[CollectLog]


@router.get("/status", response_model=CollectResult, summary="获取采集状态")
async def get_collect_status():
    service = get_data_collect_service()
    status_data = service.get_status()
    
    return CollectResult(
        status=CollectStatus(
            spider_running=status_data["spider_running"],
            pdf_running=status_data["pdf_running"],
            extract_running=status_data["extract_running"],
            classify_running=status_data["classify_running"],
            spider=SpiderStatus(**status_data["spider"]),
            pdf=PdfStatus(**status_data["pdf"]),
            extract=ExtractStatus(**status_data["extract"]),
            classify=ClassifyStatus(**status_data["classify"])
        ),
        logs=[CollectLog(**log) for log in status_data["logs"]]
    )


@router.post("/spider/start", summary="开始网页爬虫采集")
async def start_spider(config: SpiderConfig):
    service = get_data_collect_service()
    
    if service.spider_running:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="已有爬虫任务正在进行中"
        )
    
    success = await service.start_spider(config.dict())
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="启动爬虫失败，请检查Selenium是否正确安装"
        )
    
    return {
        "success": True,
        "message": "爬虫采集任务已启动"
    }


@router.post("/spider/stop", summary="停止网页爬虫采集")
async def stop_spider():
    service = get_data_collect_service()
    service.stop_spider()
    
    return {
        "success": True,
        "message": "爬虫采集任务已停止"
    }


@router.post("/pdf/start", summary="开始PDF解析")
async def start_pdf_parse(config: PdfConfig):
    service = get_data_collect_service()
    
    if service.pdf_running:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="已有PDF解析任务正在进行中"
        )
    
    success = await service.start_pdf_parse(config.dict())
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="启动PDF解析失败"
        )
    
    return {
        "success": True,
        "message": "PDF解析任务已启动"
    }


@router.post("/pdf/stop", summary="停止PDF解析")
async def stop_pdf_parse():
    service = get_data_collect_service()
    service.stop_pdf_parse()
    
    return {
        "success": True,
        "message": "PDF解析任务已停止"
    }


@router.post("/extract/start", summary="开始LLM数据提取")
async def start_extract(config: ExtractConfig):
    service = get_data_collect_service()
    
    if service.extract_running:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="已有数据提取任务正在进行中"
        )
    
    success = await service.start_extract(config.dict())
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="启动数据提取失败"
        )
    
    return {
        "success": True,
        "message": "数据提取任务已启动"
    }


@router.post("/extract/stop", summary="停止LLM数据提取")
async def stop_extract():
    service = get_data_collect_service()
    service.stop_extract()
    
    return {
        "success": True,
        "message": "数据提取任务已停止"
    }


@router.post("/classify/start", summary="开始CLIP图像分类")
async def start_classify(config: ClassifyConfig):
    service = get_data_collect_service()
    
    if service.classify_running:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="已有图像分类任务正在进行中"
        )
    
    success = await service.start_classify(config.dict())
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="启动图像分类失败"
        )
    
    return {
        "success": True,
        "message": "图像分类任务已启动"
    }


@router.post("/classify/stop", summary="停止CLIP图像分类")
async def stop_classify():
    service = get_data_collect_service()
    service.stop_classify()
    
    return {
        "success": True,
        "message": "图像分类任务已停止"
    }


@router.delete("/logs", summary="清空采集日志")
async def clear_collect_logs():
    service = get_data_collect_service()
    service.clear_logs()
    
    return {
        "success": True,
        "message": "日志已清空"
    }
