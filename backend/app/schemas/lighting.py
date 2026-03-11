"""
灯具推荐相关Schema V2 - 增强版
支持多维度评分、匹配原因、用户偏好等功能
"""

from typing import Optional, List, Dict, Any, Tuple
from pydantic import BaseModel, Field
from datetime import datetime


class FixtureSearchParams(BaseModel):
    """灯具搜索参数"""
    query: Optional[str] = Field(None, description="搜索关键词")
    min_power: Optional[float] = Field(None, description="最小功率(W)")
    max_power: Optional[float] = Field(None, description="最大功率(W)")
    min_flux: Optional[float] = Field(None, description="最小光通量(lm)")
    max_flux: Optional[float] = Field(None, description="最大光通量(lm)")
    min_cct: Optional[float] = Field(None, description="最小色温(K)")
    max_cct: Optional[float] = Field(None, description="最大色温(K)")
    min_cri: Optional[float] = Field(None, description="最小显色指数")
    max_cri: Optional[float] = Field(None, description="最大显色指数")
    brand: Optional[str] = Field(None, description="品牌筛选")
    top_k: int = Field(10, description="返回数量")
    user_id: Optional[int] = Field(None, description="用户ID，用于个性化排序")


class FixtureRecommendRequest(BaseModel):
    """灯具推荐请求 - 增强版"""
    user_requirement: str = Field(..., description="用户需求描述")
    room_type: Optional[str] = Field(None, description="房间类型: living_room, bedroom, office, kitchen, bathroom, study, restaurant, retail, warehouse, corridor")
    area_sqm: Optional[float] = Field(None, description="面积(平方米)")
    style_preference: Optional[str] = Field(None, description="风格偏好: modern, minimalist, nordic, industrial, chinese, luxury, warm, bright")
    budget_min: Optional[float] = Field(None, description="最低预算")
    budget_max: Optional[float] = Field(None, description="最高预算")
    top_k: int = Field(5, description="推荐数量")
    user_id: Optional[int] = Field(None, description="用户ID，用于个性化推荐")


class FixtureParameters(BaseModel):
    """灯具参数"""
    power_w: Optional[float] = Field(None, description="功率(W)")
    flux_lm: Optional[float] = Field(None, description="光通量(lm)")
    cct_k: Optional[float] = Field(None, description="色温(K)")
    cri_ra: Optional[float] = Field(None, description="显色指数")
    beam_angle: Optional[float] = Field(None, description="光束角度")


class ScoreBreakdown(BaseModel):
    """评分明细"""
    param_match: float = Field(0.0, description="参数匹配度")
    semantic_similarity: float = Field(0.0, description="语义相似度")
    room_suitability: float = Field(0.0, description="房间适用性")
    brand_preference: float = Field(0.0, description="品牌偏好匹配")
    price_fit: float = Field(0.0, description="价格适配度")
    completeness: float = Field(0.0, description="数据完整度")


class FixtureItemV2(BaseModel):
    """灯具产品项 - 增强版"""
    id: int = Field(..., description="产品ID")
    product_model: str = Field(..., description="产品型号")
    product_code: Optional[str] = Field(None, description="产品编号")
    brand: str = Field(..., description="品牌")
    parameters: FixtureParameters = Field(..., description="灯具参数")
    image_url: Optional[str] = Field(None, description="产品图片URL")
    source_folder: Optional[str] = Field(None, description="源文件夹")
    score: Optional[float] = Field(None, description="综合匹配分数(0-1)")
    score_breakdown: Optional[ScoreBreakdown] = Field(None, description="评分明细")
    match_reasons: Optional[List[str]] = Field(None, description="匹配原因列表")


class FixtureItem(BaseModel):
    """灯具产品项 - 兼容旧版"""
    id: int = Field(..., description="产品ID")
    product_model: str = Field(..., description="产品型号")
    product_code: Optional[str] = Field(None, description="产品编号")
    brand: str = Field(..., description="品牌")
    parameters: FixtureParameters = Field(..., description="灯具参数")
    image_url: Optional[str] = Field(None, description="产品图片URL")
    source_folder: Optional[str] = Field(None, description="源文件夹")


class FixtureSearchResult(BaseModel):
    """灯具搜索结果"""
    items: List[FixtureItem] = Field(default_factory=list, description="灯具列表")
    total: int = Field(0, description="总数")


class FixtureRecommendResultV2(BaseModel):
    """灯具推荐结果 - 增强版"""
    user_requirement: str = Field(..., description="用户需求")
    room_type: Optional[str] = Field(None, description="房间类型")
    area_sqm: Optional[float] = Field(None, description="面积")
    fixtures: List[FixtureItemV2] = Field(default_factory=list, description="推荐灯具列表")
    design_suggestion: Optional[str] = Field(None, description="设计建议")
    total_count: int = Field(0, description="推荐数量")
    generated_at: str = Field(..., description="生成时间")
    search_params: Optional[Dict[str, Any]] = Field(None, description="搜索参数")


class FixtureRecommendResult(BaseModel):
    """灯具推荐结果 - 兼容旧版"""
    user_requirement: str = Field(..., description="用户需求")
    room_type: Optional[str] = Field(None, description="房间类型")
    area_sqm: Optional[float] = Field(None, description="面积")
    fixtures: List[FixtureItem] = Field(default_factory=list, description="推荐灯具列表")
    design_suggestion: Optional[str] = Field(None, description="设计建议")
    total_count: int = Field(0, description="推荐数量")
    generated_at: str = Field(..., description="生成时间")


class RoomLightingStandard(BaseModel):
    """房间照明标准"""
    illuminance_range: Tuple[int, int] = Field(..., description="照度范围(lux)")
    ugr_max: int = Field(..., description="最大统一眩光值")
    cri_min: int = Field(..., description="最小显色指数")
    cct_range: Tuple[int, int] = Field(..., description="色温范围(K)")
    lpd_max: float = Field(..., description="最大功率密度(W/m²)")
    recommended_fixture_types: List[str] = Field(default_factory=list, description="推荐灯具类型")


class RoomStandardsResult(BaseModel):
    """房间标准结果"""
    standards: Dict[str, RoomLightingStandard] = Field(default_factory=dict, description="各房间类型照明标准")


class DesignRegion(BaseModel):
    """功能区域"""
    区域名称: str = Field(..., description="区域名称")
    面积: float = Field(..., description="面积(平方米)")
    高度: Optional[float] = Field(None, description="高度(米)")


class DesignProposalRequest(BaseModel):
    """设计方案生成请求"""
    名称: Optional[str] = Field(None, description="项目名称")
    功能区域: List[DesignRegion] = Field(..., description="功能区域列表")
    需求: List[str] = Field(default_factory=list, description="需求列表")
    top_k: int = Field(3, description="每个区域推荐的灯具数量")


class InteriorDesignRequest(BaseModel):
    """室内设计生成请求"""
    user_requirement: str = Field(..., description="用户需求描述")
    room_type: Optional[str] = Field(None, description="房间类型")
    area_sqm: Optional[float] = Field(None, description="面积(平方米)")
    style_preference: Optional[str] = Field(None, description="风格偏好")
    selected_fixtures: Optional[List[int]] = Field(None, description="已选灯具ID列表")
    reference_image_url: Optional[str] = Field(None, description="参考图片URL")
    generate_recommendation: bool = Field(True, description="是否自动生成灯具推荐")


class InteriorDesignResult(BaseModel):
    """室内设计生成结果"""
    id: Optional[int] = Field(None, description="设计记录ID")
    user_requirement: str = Field(..., description="用户需求")
    room_type: Optional[str] = Field(None, description="房间类型")
    area_sqm: Optional[float] = Field(None, description="面积")
    style_preference: Optional[str] = Field(None, description="风格偏好")
    recommended_fixtures: List[FixtureItem] = Field(default_factory=list, description="推荐灯具")
    design_suggestion: Optional[str] = Field(None, description="设计建议")
    generated_image_url: Optional[str] = Field(None, description="生成的效果图URL")
    status: str = Field("pending", description="状态: pending, processing, completed, failed")
    error_message: Optional[str] = Field(None, description="错误信息")
    created_at: Optional[str] = Field(None, description="创建时间")


class DesignProposalResult(BaseModel):
    """设计方案生成结果"""
    design_id: str = Field(..., description="设计ID")
    user_requirement: Dict[str, Any] = Field(..., description="用户需求")
    preliminary_design: Dict[str, Any] = Field(default_factory=dict, description="初步设计方案")
    fixtures_by_region: Dict[str, List[Dict]] = Field(default_factory=dict, description="各区域推荐灯具")
    final_design: Dict[str, Any] = Field(default_factory=dict, description="最终设计方案")
    total_budget: float = Field(0, description="项目总预算")
    generated_at: str = Field(..., description="生成时间")


class BrandListResult(BaseModel):
    """品牌列表结果"""
    brands: List[str] = Field(default_factory=list, description="品牌列表")


class StatisticsResultV2(BaseModel):
    """统计信息结果 - 增强版"""
    total_products: int = Field(0, description="产品总数")
    total_brands: int = Field(0, description="品牌总数")
    milvus_connected: bool = Field(False, description="Milvus连接状态")
    embeddings_loaded: bool = Field(False, description="嵌入模型加载状态")
    llm_loaded: bool = Field(False, description="LLM模型加载状态")
    cache_size: int = Field(0, description="缓存大小")
    room_standards_count: int = Field(0, description="房间标准数量")


class StatisticsResult(BaseModel):
    """统计信息结果 - 兼容旧版"""
    total_products: int = Field(0, description="产品总数")
    total_brands: int = Field(0, description="品牌总数")
    milvus_connected: bool = Field(False, description="Milvus连接状态")
    embeddings_loaded: bool = Field(False, description="嵌入模型加载状态")
    llm_loaded: bool = Field(False, description="LLM模型加载状态")


class UserPreferenceUpdate(BaseModel):
    """用户偏好更新请求"""
    user_id: int = Field(..., description="用户ID")
    product_id: int = Field(..., description="产品ID")
    room_type: Optional[str] = Field(None, description="房间类型")
    style_preference: Optional[str] = Field(None, description="风格偏好")


class UserPreferenceResult(BaseModel):
    """用户偏好结果"""
    user_id: int = Field(..., description="用户ID")
    preferred_brands: List[str] = Field(default_factory=list, description="偏好品牌")
    preferred_styles: List[str] = Field(default_factory=list, description="偏好风格")
    price_range: Optional[Tuple[float, float]] = Field(None, description="价格偏好范围")
    frequent_room_types: List[str] = Field(default_factory=list, description="常用房间类型")


ROOM_TYPES = [
    {"value": "living_room", "label": "客厅"},
    {"value": "bedroom", "label": "卧室"},
    {"value": "office", "label": "办公室"},
    {"value": "kitchen", "label": "厨房"},
    {"value": "bathroom", "label": "浴室"},
    {"value": "study", "label": "书房"},
    {"value": "restaurant", "label": "餐厅"},
    {"value": "retail", "label": "零售店"},
    {"value": "warehouse", "label": "仓库"},
    {"value": "corridor", "label": "走廊"},
]

STYLE_PREFERENCES = [
    {"value": "modern", "label": "现代简约"},
    {"value": "minimalist", "label": "极简风格"},
    {"value": "nordic", "label": "北欧风格"},
    {"value": "industrial", "label": "工业风格"},
    {"value": "chinese", "label": "中式风格"},
    {"value": "luxury", "label": "轻奢风格"},
    {"value": "warm", "label": "温馨风格"},
    {"value": "bright", "label": "明亮风格"},
]
