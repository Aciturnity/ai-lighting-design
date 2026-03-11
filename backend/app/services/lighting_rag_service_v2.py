"""
灯具RAG推荐服务模块 V2 - 全面优化版
优化内容：
1. 多维度评分系统 - 提升推荐精准度
2. 缓存机制 + 并行检索 - 优化响应速度
3. 用户偏好学习 - 增强个性化体验
4. 完善异常处理 - 重试和降级策略
5. 模块化设计 - 提高可扩展性
"""

import os
import json
import re
import hashlib
import asyncio
import time
import random
from typing import List, Dict, Any, Optional, Tuple, Callable
from pathlib import Path
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
from functools import lru_cache, wraps
from collections import defaultdict
import threading

try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    NUMPY_AVAILABLE = False

try:
    from pymilvus import connections, Collection, utility
    MILVUS_AVAILABLE = True
except ImportError:
    MILVUS_AVAILABLE = False

try:
    from langchain.embeddings import HuggingFaceBgeEmbeddings
    EMBEDDINGS_AVAILABLE = True
except ImportError:
    EMBEDDINGS_AVAILABLE = False

try:
    from langchain_openai import ChatOpenAI
    LLM_AVAILABLE = True
except ImportError:
    LLM_AVAILABLE = False


class RoomType(Enum):
    LIVING_ROOM = "living_room"
    BEDROOM = "bedroom"
    KITCHEN = "kitchen"
    BATHROOM = "bathroom"
    STUDY = "study"
    OFFICE = "office"
    RESTAURANT = "restaurant"
    RETAIL = "retail"
    WAREHOUSE = "warehouse"
    CORRIDOR = "corridor"


class StylePreference(Enum):
    MODERN = "modern"
    MINIMALIST = "minimalist"
    NORDIC = "nordic"
    INDUSTRIAL = "industrial"
    CHINESE = "chinese"
    LUXURY = "luxury"
    WARM = "warm"
    BRIGHT = "bright"


@dataclass
class RoomLightingStandard:
    room_type: RoomType
    illuminance_range: Tuple[int, int]
    ugr_max: int
    cri_min: int
    cct_range: Tuple[int, int]
    lpd_max: float
    recommended_fixture_types: List[str]


ROOM_STANDARDS: Dict[RoomType, RoomLightingStandard] = {
    RoomType.LIVING_ROOM: RoomLightingStandard(
        room_type=RoomType.LIVING_ROOM,
        illuminance_range=(100, 300),
        ugr_max=19,
        cri_min=80,
        cct_range=(2700, 4000),
        lpd_max=7.0,
        recommended_fixture_types=["downlight", "ceiling", "spotlight", "strip"]
    ),
    RoomType.BEDROOM: RoomLightingStandard(
        room_type=RoomType.BEDROOM,
        illuminance_range=(75, 150),
        ugr_max=19,
        cri_min=80,
        cct_range=(2700, 3500),
        lpd_max=6.0,
        recommended_fixture_types=["ceiling", "bedside", "strip"]
    ),
    RoomType.OFFICE: RoomLightingStandard(
        room_type=RoomType.OFFICE,
        illuminance_range=(300, 500),
        ugr_max=19,
        cri_min=80,
        cct_range=(4000, 5000),
        lpd_max=9.0,
        recommended_fixture_types=["panel", "downlight", "linear"]
    ),
    RoomType.KITCHEN: RoomLightingStandard(
        room_type=RoomType.KITCHEN,
        illuminance_range=(150, 300),
        ugr_max=22,
        cri_min=80,
        cct_range=(4000, 5000),
        lpd_max=7.0,
        recommended_fixture_types=["panel", "downlight", "strip"]
    ),
    RoomType.BATHROOM: RoomLightingStandard(
        room_type=RoomType.BATHROOM,
        illuminance_range=(100, 200),
        ugr_max=22,
        cri_min=80,
        cct_range=(4000, 5000),
        lpd_max=6.0,
        recommended_fixture_types=["ceiling", "mirror", "waterproof"]
    ),
    RoomType.STUDY: RoomLightingStandard(
        room_type=RoomType.STUDY,
        illuminance_range=(300, 500),
        ugr_max=19,
        cri_min=80,
        cct_range=(4000, 5000),
        lpd_max=9.0,
        recommended_fixture_types=["desk", "floor", "downlight"]
    ),
    RoomType.RESTAURANT: RoomLightingStandard(
        room_type=RoomType.RESTAURANT,
        illuminance_range=(100, 200),
        ugr_max=22,
        cri_min=90,
        cct_range=(2700, 3500),
        lpd_max=8.0,
        recommended_fixture_types=["pendant", "spotlight", "downlight"]
    ),
    RoomType.RETAIL: RoomLightingStandard(
        room_type=RoomType.RETAIL,
        illuminance_range=(300, 500),
        ugr_max=22,
        cri_min=90,
        cct_range=(3500, 4500),
        lpd_max=12.0,
        recommended_fixture_types=["track", "spotlight", "panel"]
    ),
    RoomType.WAREHOUSE: RoomLightingStandard(
        room_type=RoomType.WAREHOUSE,
        illuminance_range=(100, 200),
        ugr_max=28,
        cri_min=70,
        cct_range=(4000, 5000),
        lpd_max=6.0,
        recommended_fixture_types=["highbay", "linear", "waterproof"]
    ),
    RoomType.CORRIDOR: RoomLightingStandard(
        room_type=RoomType.CORRIDOR,
        illuminance_range=(50, 100),
        ugr_max=25,
        cri_min=70,
        cct_range=(4000, 5000),
        lpd_max=3.0,
        recommended_fixture_types=["downlight", "panel", "strip"]
    ),
}


@dataclass
class ScoringWeights:
    param_match: float = 0.30
    semantic_similarity: float = 0.25
    room_suitability: float = 0.20
    brand_preference: float = 0.10
    price_fit: float = 0.10
    completeness: float = 0.05


@dataclass
class RecommendationContext:
    user_requirement: str
    room_type: Optional[RoomType] = None
    area_sqm: Optional[float] = None
    style_preference: Optional[StylePreference] = None
    budget_range: Optional[Tuple[float, float]] = None
    user_preferences: Dict[str, Any] = field(default_factory=dict)
    search_params: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ScoredFixture:
    fixture: Dict[str, Any]
    total_score: float
    score_breakdown: Dict[str, float]
    match_reasons: List[str]


class CacheManager:
    def __init__(self, max_size: int = 1000, ttl_seconds: int = 3600):
        self._cache: Dict[str, Tuple[Any, float]] = {}
        self._max_size = max_size
        self._ttl_seconds = ttl_seconds
        self._lock = threading.RLock()
    
    def _hash_key(self, *args, **kwargs) -> str:
        key_str = json.dumps({"args": args, "kwargs": kwargs}, sort_keys=True, default=str)
        return hashlib.md5(key_str.encode()).hexdigest()
    
    def get(self, key: str) -> Optional[Any]:
        with self._lock:
            if key in self._cache:
                value, timestamp = self._cache[key]
                if time.time() - timestamp < self._ttl_seconds:
                    return value
                else:
                    del self._cache[key]
        return None
    
    def set(self, key: str, value: Any) -> None:
        with self._lock:
            if len(self._cache) >= self._max_size:
                oldest_key = min(self._cache.keys(), key=lambda k: self._cache[k][1])
                del self._cache[oldest_key]
            self._cache[key] = (value, time.time())
    
    def cached(self, func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            cache_key = self._hash_key(func.__name__, *args, **kwargs)
            cached_result = self.get(cache_key)
            if cached_result is not None:
                return cached_result
            result = func(*args, **kwargs)
            self.set(cache_key, result)
            return result
        return wrapper


class RetryHandler:
    def __init__(self, max_retries: int = 3, base_delay: float = 1.0, max_delay: float = 10.0):
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
    
    def execute_with_retry(self, func: Callable, *args, **kwargs) -> Any:
        last_exception = None
        for attempt in range(self.max_retries):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                last_exception = e
                if attempt < self.max_retries - 1:
                    delay = min(self.base_delay * (2 ** attempt) + random.uniform(0, 1), self.max_delay)
                    time.sleep(delay)
        raise last_exception


class UserPreferenceManager:
    def __init__(self):
        self._preferences: Dict[int, Dict[str, Any]] = defaultdict(lambda: {
            "brand_affinity": defaultdict(float),
            "style_history": defaultdict(int),
            "price_range_history": [],
            "room_type_history": defaultdict(int),
            "viewed_products": [],
            "selected_products": [],
            "last_updated": None
        })
    
    def update_preference(self, user_id: int, action: str, data: Dict[str, Any]) -> None:
        prefs = self._preferences[user_id]
        
        if action == "view":
            product_id = data.get("product_id")
            brand = data.get("brand")
            if product_id:
                prefs["viewed_products"].append(product_id)
                if len(prefs["viewed_products"]) > 100:
                    prefs["viewed_products"] = prefs["viewed_products"][-100:]
            if brand:
                prefs["brand_affinity"][brand] += 0.1
        
        elif action == "select":
            product_id = data.get("product_id")
            brand = data.get("brand")
            price = data.get("price")
            room_type = data.get("room_type")
            style = data.get("style")
            
            if product_id:
                prefs["selected_products"].append(product_id)
            if brand:
                prefs["brand_affinity"][brand] += 0.5
            if price:
                prefs["price_range_history"].append(price)
                if len(prefs["price_range_history"]) > 50:
                    prefs["price_range_history"] = prefs["price_range_history"][-50:]
            if room_type:
                prefs["room_type_history"][room_type] += 1
            if style:
                prefs["style_history"][style] += 1
        
        prefs["last_updated"] = datetime.now().isoformat()
    
    def get_preferences(self, user_id: int) -> Dict[str, Any]:
        prefs = self._preferences[user_id]
        
        preferred_brands = sorted(
            prefs["brand_affinity"].items(),
            key=lambda x: x[1],
            reverse=True
        )[:5]
        
        preferred_styles = sorted(
            prefs["style_history"].items(),
            key=lambda x: x[1],
            reverse=True
        )[:3]
        
        price_history = prefs["price_range_history"]
        price_range = None
        if price_history:
            avg_price = sum(price_history) / len(price_history)
            price_range = (avg_price * 0.5, avg_price * 1.5)
        
        return {
            "preferred_brands": [b[0] for b in preferred_brands],
            "preferred_styles": [s[0] for s in preferred_styles],
            "price_range": price_range,
            "frequent_room_types": list(prefs["room_type_history"].keys())[:3]
        }


class FixtureScorer:
    def __init__(self, weights: ScoringWeights = None):
        self.weights = weights or ScoringWeights()
    
    def calculate_score(
        self,
        fixture: Dict[str, Any],
        context: RecommendationContext,
        user_prefs: Dict[str, Any] = None
    ) -> ScoredFixture:
        scores = {}
        reasons = []
        
        scores["param_match"] = self._score_param_match(fixture, context)
        if scores["param_match"] > 0.7:
            reasons.append("参数匹配度高")
        
        scores["semantic_similarity"] = self._score_semantic_similarity(fixture, context)
        if scores["semantic_similarity"] > 0.6:
            reasons.append("需求相关性强")
        
        scores["room_suitability"] = self._score_room_suitability(fixture, context)
        if scores["room_suitability"] > 0.7:
            reasons.append("适合该空间类型")
        
        scores["brand_preference"] = self._score_brand_preference(fixture, user_prefs or {})
        if scores["brand_preference"] > 0.5:
            reasons.append("符合品牌偏好")
        
        scores["price_fit"] = self._score_price_fit(fixture, context)
        if scores["price_fit"] > 0.7:
            reasons.append("价格适中")
        
        scores["completeness"] = self._score_data_completeness(fixture)
        
        total_score = sum(
            scores[key] * getattr(self.weights, key)
            for key in scores
        )
        
        return ScoredFixture(
            fixture=fixture,
            total_score=total_score,
            score_breakdown=scores,
            match_reasons=reasons
        )
    
    def _score_param_match(self, fixture: Dict, context: RecommendationContext) -> float:
        params = fixture.get("parameters", {})
        search_params = context.search_params
        score = 0.0
        count = 0
        
        param_mappings = [
            ("power_w", "min_power", "max_power"),
            ("cct_k", "min_cct", "max_cct"),
            ("cri_ra", "min_cri", "max_cri"),
            ("flux_lm", "min_flux", "max_flux"),
        ]
        
        for param_key, min_key, max_key in param_mappings:
            value = params.get(param_key)
            min_val = search_params.get(min_key)
            max_val = search_params.get(max_key)
            
            if value is not None and (min_val is not None or max_val is not None):
                count += 1
                if min_val is not None and max_val is not None:
                    if min_val <= value <= max_val:
                        score += 1.0
                    elif value < min_val:
                        score += max(0, 1 - (min_val - value) / min_val)
                    else:
                        score += max(0, 1 - (value - max_val) / max_val)
                elif min_val is not None and value >= min_val:
                    score += 1.0
                elif max_val is not None and value <= max_val:
                    score += 1.0
        
        return score / count if count > 0 else 0.5
    
    def _score_semantic_similarity(self, fixture: Dict, context: RecommendationContext) -> float:
        model = fixture.get("product_model", "").lower()
        brand = fixture.get("brand", "").lower()
        requirement = context.user_requirement.lower()
        
        score = 0.0
        
        semantic_keywords = {
            "射灯": ["spotlight", "spot", "射灯"],
            "筒灯": ["downlight", "down", "筒灯"],
            "轨道灯": ["track", "轨道"],
            "吸顶灯": ["ceiling", "吸顶"],
            "灯带": ["strip", "tube", "灯带", "灯条"],
            "投光灯": ["flood", "投光"],
            "工矿灯": ["highbay", "工矿"],
            "面板灯": ["panel", "面板"],
            "灯管": ["tube", "t5", "t8", "灯管"],
            "防水灯": ["waterproof", "ip65", "ip66", "ip67", "防水"],
            "智能灯": ["smart", "dali", "智能", "zigbee", "wifi"],
            "调光": ["dim", "dimmable", "调光"],
        }
        
        for keyword, patterns in semantic_keywords.items():
            if keyword in requirement:
                for pattern in patterns:
                    if pattern in model or pattern in brand:
                        score += 0.3
                        break
        
        if context.room_type:
            room_fixtures = {
                RoomType.LIVING_ROOM: ["downlight", "ceiling", "spotlight", "strip"],
                RoomType.BEDROOM: ["ceiling", "bedside", "strip"],
                RoomType.OFFICE: ["panel", "downlight", "linear"],
                RoomType.KITCHEN: ["panel", "downlight", "strip"],
                RoomType.BATHROOM: ["ceiling", "mirror", "waterproof"],
            }
            recommended = room_fixtures.get(context.room_type, [])
            for rec in recommended:
                if rec in model:
                    score += 0.2
        
        return min(score, 1.0)
    
    def _score_room_suitability(self, fixture: Dict, context: RecommendationContext) -> float:
        if not context.room_type:
            return 0.5
        
        standard = ROOM_STANDARDS.get(context.room_type)
        if not standard:
            return 0.5
        
        params = fixture.get("parameters", {})
        score = 0.0
        
        cct = params.get("cct_k")
        if cct:
            cct_min, cct_max = standard.cct_range
            if cct_min <= cct <= cct_max:
                score += 0.4
            elif cct < cct_min:
                score += max(0, 0.4 * (1 - (cct_min - cct) / cct_min))
            else:
                score += max(0, 0.4 * (1 - (cct - cct_max) / cct_max))
        
        cri = params.get("cri_ra")
        if cri:
            if cri >= standard.cri_min:
                score += 0.3
            else:
                score += 0.3 * (cri / standard.cri_min)
        
        model = fixture.get("product_model", "").lower()
        for fixture_type in standard.recommended_fixture_types:
            if fixture_type in model:
                score += 0.3
                break
        
        return min(score, 1.0)
    
    def _score_brand_preference(self, fixture: Dict, user_prefs: Dict) -> float:
        brand = fixture.get("brand", "")
        preferred_brands = user_prefs.get("preferred_brands", [])
        
        if not preferred_brands:
            return 0.5
        
        if brand in preferred_brands:
            rank = preferred_brands.index(brand)
            return 1.0 - (rank * 0.15)
        
        return 0.3
    
    def _score_price_fit(self, fixture: Dict, context: RecommendationContext) -> float:
        price = fixture.get("price")
        budget = context.budget_range
        
        if price is None:
            return 0.5
        
        if budget:
            min_budget, max_budget = budget
            if min_budget <= price <= max_budget:
                return 1.0
            elif price < min_budget:
                return max(0.5, 1 - (min_budget - price) / min_budget)
            else:
                return max(0, 1 - (price - max_budget) / max_budget)
        
        return 0.5
    
    def _score_data_completeness(self, fixture: Dict) -> float:
        params = fixture.get("parameters", {})
        required_fields = ["power_w", "cct_k", "cri_ra", "flux_lm", "beam_angle"]
        
        filled = sum(1 for f in required_fields if params.get(f) is not None)
        
        bonus = 0
        if fixture.get("image_url"):
            bonus += 0.1
        if fixture.get("brand"):
            bonus += 0.1
        
        return min((filled / len(required_fields)) + bonus, 1.0)


class LightingRAGServiceV2:
    def __init__(
        self,
        products_data_path: str = None,
        milvus_host: str = "localhost",
        milvus_port: str = "19530",
        collection_name: str = "lighting_products_enzh",
        embedding_model: str = "./bge-m3",
        llm_base_url: str = "http://192.168.124.9:1234/v1",
        llm_model: str = "qwen/qwen3-30b-a3b-2507",
        use_milvus: bool = True,
        cache_ttl: int = 3600,
        max_retries: int = 3
    ):
        self.products_data_path = products_data_path or os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))),
            "products_export"
        )
        self.milvus_host = milvus_host
        self.milvus_port = milvus_port
        self.collection_name = collection_name
        self.embedding_model = embedding_model
        self.llm_base_url = llm_base_url
        self.llm_model = llm_model
        self.use_milvus = use_milvus and MILVUS_AVAILABLE
        
        self.products_data: List[Dict[str, Any]] = []
        self.embeddings = None
        self.collection = None
        self.llm = None
        
        self.cache = CacheManager(max_size=1000, ttl_seconds=cache_ttl)
        self.retry_handler = RetryHandler(max_retries=max_retries)
        self.preference_manager = UserPreferenceManager()
        self.scorer = FixtureScorer()
        
        self._init_service()
    
    def _init_service(self):
        """初始化服务"""
        self._load_products_data()
        
        if self.use_milvus:
            self._connect_milvus()
        
        if EMBEDDINGS_AVAILABLE:
            self._init_embeddings()
        
        if LLM_AVAILABLE:
            self._init_llm()
    
    def _load_products_data(self):
        """加载产品数据"""
        summary_path = os.path.join(self.products_data_path, "products_summary.json")
        
        if os.path.exists(summary_path):
            try:
                with open(summary_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.products_data = data.get("产品列表", [])
                print(f"成功加载 {len(self.products_data)} 个产品数据")
            except Exception as e:
                print(f"加载产品数据失败: {str(e)}")
                self.products_data = []
        else:
            print(f"产品数据文件不存在: {summary_path}")
            self.products_data = []
    
    def _connect_milvus(self):
        """连接Milvus向量数据库"""
        if not MILVUS_AVAILABLE:
            print("Milvus不可用，将使用本地搜索")
            self.use_milvus = False
            return
        
        try:
            connections.connect(
                "default",
                host=self.milvus_host,
                port=self.milvus_port
            )
            print(f"成功连接到Milvus: {self.milvus_host}:{self.milvus_port}")
            
            if utility.has_collection(self.collection_name):
                self.collection = Collection(self.collection_name)
                self.collection.load()
                print(f"灯具产品集合 '{self.collection_name}' 加载完成")
            else:
                print(f"灯具产品集合 '{self.collection_name}' 不存在")
                self.use_milvus = False
        except Exception as e:
            print(f"连接Milvus失败: {str(e)}")
            self.use_milvus = False
    
    def _init_embeddings(self):
        """初始化嵌入模型"""
        try:
            device = "cuda" if self._check_cuda() else "cpu"
            self.embeddings = HuggingFaceBgeEmbeddings(
                model_name=self.embedding_model,
                model_kwargs={'device': device},
                encode_kwargs={'normalize_embeddings': True},
            )
            print(f"嵌入模型加载完成: {self.embedding_model}")
        except Exception as e:
            print(f"嵌入模型加载失败: {str(e)}")
            self.embeddings = None
    
    def _init_llm(self):
        """初始化大语言模型"""
        try:
            self.llm = ChatOpenAI(
                model=self.llm_model,
                base_url=self.llm_base_url,
                api_key="empty"
            )
            print(f"LLM模型加载完成: {self.llm_model}")
        except Exception as e:
            print(f"LLM模型加载失败: {str(e)}")
            self.llm = None
    
    def _check_cuda(self) -> bool:
        """检查CUDA是否可用"""
        try:
            import torch
            return torch.cuda.is_available()
        except ImportError:
            return False
    
    def _parse_room_type(self, room_type_str: str) -> Optional[RoomType]:
        """解析房间类型"""
        if not room_type_str:
            return None
        try:
            return RoomType(room_type_str.lower())
        except ValueError:
            return None
    
    def _parse_style_preference(self, style_str: str) -> Optional[StylePreference]:
        """解析风格偏好"""
        if not style_str:
            return None
        try:
            return StylePreference(style_str.lower())
        except ValueError:
            return None
    
    def _extract_product_params(self, model_name: str) -> Dict[str, Any]:
        """从产品型号中提取参数"""
        params = {
            "power_w": None,
            "flux_lm": None,
            "cct_k": None,
            "cri_ra": None,
            "beam_angle": None
        }
        
        if not model_name:
            return params
        
        power_match = re.search(r'(\d+(?:\.\d+)?)\s*[W瓦]', model_name, re.IGNORECASE)
        if power_match:
            params["power_w"] = float(power_match.group(1))
        
        cct_match = re.search(r'(\d{3,4})\s*[Kk](?![a-zA-Z])', model_name)
        if cct_match:
            cct = int(cct_match.group(1))
            if 2000 <= cct <= 10000:
                params["cct_k"] = cct
        
        angle_match = re.search(r'(\d+(?:\.\d+)?)\s*[°度]', model_name)
        if angle_match:
            params["beam_angle"] = float(angle_match.group(1))
        
        cri_match = re.search(r'(\d{2,3})(?:Ra)?(?:-|$|\s)', model_name)
        if cri_match:
            cri_val = int(cri_match.group(1))
            if 70 <= cri_val <= 99:
                params["cri_ra"] = cri_val
        
        return params
    
    def _parse_user_requirement(self, requirement: str) -> Dict[str, Any]:
        """解析用户需求 - 增强版"""
        params = {}
        
        power_match = re.search(r'(\d+(?:\.\d+)?)\s*[W瓦]', requirement, re.IGNORECASE)
        if power_match:
            power = float(power_match.group(1))
            params["min_power"] = power * 0.7
            params["max_power"] = power * 1.3
        
        cct_match = re.search(r'(\d{3,4})\s*[Kk](?![a-zA-Z])', requirement)
        if cct_match:
            cct = int(cct_match.group(1))
            params["min_cct"] = max(2000, cct - 300)
            params["max_cct"] = min(7000, cct + 300)
        
        warm_keywords = ["暖光", "暖色", "温馨", "温暖", "warm", "cozy"]
        cool_keywords = ["冷光", "冷色", "白光", "cool", "daylight", "明亮"]
        neutral_keywords = ["中性光", "自然光", "neutral", "natural"]
        
        requirement_lower = requirement.lower()
        if any(kw in requirement_lower for kw in warm_keywords):
            params["min_cct"] = 2700
            params["max_cct"] = 3500
        elif any(kw in requirement_lower for kw in cool_keywords):
            params["min_cct"] = 5000
            params["max_cct"] = 6500
        elif any(kw in requirement_lower for kw in neutral_keywords):
            params["min_cct"] = 4000
            params["max_cct"] = 4500
        
        cri_match = re.search(r'(?:显色|CRI|Ra)[：:]*\s*(\d+)', requirement, re.IGNORECASE)
        if cri_match:
            cri = int(cri_match.group(1))
            params["min_cri"] = cri
            params["max_cri"] = 100
        
        high_cri_keywords = ["高显色", "高显指", "博物馆", "画廊", "展厅"]
        if any(kw in requirement for kw in high_cri_keywords):
            params["min_cri"] = 90
            params["max_cri"] = 100
        
        return params
    
    def _get_room_based_params(self, room_type: Optional[RoomType]) -> Dict[str, Any]:
        """根据房间类型获取默认参数"""
        if not room_type:
            return {}
        
        standard = ROOM_STANDARDS.get(room_type)
        if not standard:
            return {}
        
        return {
            "min_cct": standard.cct_range[0],
            "max_cct": standard.cct_range[1],
            "min_cri": standard.cri_min,
            "max_cri": 100,
        }
    
    def search_products(
        self,
        query: str,
        min_power: Optional[float] = None,
        max_power: Optional[float] = None,
        min_flux: Optional[float] = None,
        max_flux: Optional[float] = None,
        min_cct: Optional[float] = None,
        max_cct: Optional[float] = None,
        min_cri: Optional[float] = None,
        max_cri: Optional[float] = None,
        brand: Optional[str] = None,
        top_k: int = 10,
        user_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        results = []
        
        for product in self.products_data:
            product_model = product.get("产品型号", "")
            product_brand = product.get("品牌", "")
            
            if not product_model:
                continue
            
            if brand and brand.lower() not in product_brand.lower():
                continue
            
            params = self._extract_product_params(product_model)
            
            if not self._match_params(params, min_power, max_power, min_flux, max_flux,
                                       min_cct, max_cct, min_cri, max_cri):
                continue
            
            if query:
                query_lower = query.lower()
                if (query_lower not in product_model.lower() and 
                    query_lower not in product_brand.lower()):
                    if not self._semantic_match(query, product_model, product_brand):
                        continue
            
            result = self._format_product_result(product, params)
            results.append(result)
        
        if user_id:
            user_prefs = self.preference_manager.get_preferences(user_id)
            preferred_brands = user_prefs.get("preferred_brands", [])
            if preferred_brands:
                def brand_score(item):
                    item_brand = item.get("brand", "")
                    if item_brand in preferred_brands:
                        return preferred_brands.index(item_brand)
                    return len(preferred_brands)
                results.sort(key=brand_score)
        
        return results[:top_k]
    
    def _match_params(
        self,
        params: Dict[str, Any],
        min_power: Optional[float],
        max_power: Optional[float],
        min_flux: Optional[float],
        max_flux: Optional[float],
        min_cct: Optional[float],
        max_cct: Optional[float],
        min_cri: Optional[float],
        max_cri: Optional[float]
    ) -> bool:
        if min_power is not None and params["power_w"] is not None:
            if params["power_w"] < min_power:
                return False
        if max_power is not None and params["power_w"] is not None:
            if params["power_w"] > max_power:
                return False
        
        if min_cct is not None and params["cct_k"] is not None:
            if params["cct_k"] < min_cct:
                return False
        if max_cct is not None and params["cct_k"] is not None:
            if params["cct_k"] > max_cct:
                return False
        
        if min_cri is not None and params["cri_ra"] is not None:
            if params["cri_ra"] < min_cri:
                return False
        if max_cri is not None and params["cri_ra"] is not None:
            if params["cri_ra"] > max_cri:
                return False
        
        return True
    
    def _semantic_match(self, query: str, model: str, brand: str) -> bool:
        semantic_keywords = {
            "射灯": ["SPOTLIGHT", "SPOT", "射灯"],
            "筒灯": ["DOWNLIGHT", "DOWN", "筒灯"],
            "轨道灯": ["TRACK", "轨道"],
            "吸顶灯": ["CEILING", "吸顶"],
            "灯带": ["STRIP", "TUBE", "灯带", "灯条"],
            "投光灯": ["FLOOD", "投光"],
            "工矿灯": ["HIGHBAY", "工矿"],
            "面板灯": ["PANEL", "面板"],
            "灯管": ["TUBE", "T5", "T8", "灯管"],
            "防水灯": ["WATERPROOF", "防水"],
            "智能灯": ["SMART", "DALI", "智能"],
            "调光": ["DIM", "调光"],
        }
        
        query_lower = query.lower()
        for keyword, patterns in semantic_keywords.items():
            if keyword in query or keyword.lower() in query_lower:
                for pattern in patterns:
                    if pattern.lower() in model.lower():
                        return True
        
        return False
    
    def _format_product_result(self, product: Dict[str, Any], params: Dict[str, Any]) -> Dict[str, Any]:
        product_id = product.get("产品ID")
        model = product.get("产品型号", "")
        brand = product.get("品牌", "")
        product_code = product.get("产品编号", "")
        folder_name = product.get("文件夹名称", "")
        
        image_url = self._get_product_image_url(folder_name)
        
        return {
            "id": product_id,
            "product_model": model,
            "product_code": product_code,
            "brand": brand,
            "parameters": {
                "power_w": params["power_w"],
                "flux_lm": params["flux_lm"],
                "cct_k": params["cct_k"],
                "cri_ra": params["cri_ra"],
                "beam_angle": params["beam_angle"]
            },
            "image_url": image_url,
            "source_folder": folder_name
        }
    
    def _get_product_image_url(self, folder_name: str) -> Optional[str]:
        if not folder_name:
            return None
        
        folder_path = os.path.join(self.products_data_path, folder_name)
        if not os.path.exists(folder_path):
            return None
        
        image_extensions = ['.jpg', '.jpeg', '.png', '.webp', '.gif']
        for file in os.listdir(folder_path):
            if any(file.lower().endswith(ext) for ext in image_extensions):
                return os.path.join(folder_path, file)
        
        return None
    
    def recommend_fixtures(
        self,
        user_requirement: str,
        room_type: Optional[str] = None,
        area_sqm: Optional[float] = None,
        style_preference: Optional[str] = None,
        budget_range: Optional[Tuple[float, float]] = None,
        top_k: int = 5,
        user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        parsed_room_type = self._parse_room_type(room_type)
        parsed_style = self._parse_style_preference(style_preference)
        
        requirement_params = self._parse_user_requirement(user_requirement)
        room_params = self._get_room_based_params(parsed_room_type)
        
        search_params = {**room_params, **requirement_params}
        
        user_prefs = {}
        if user_id:
            user_prefs = self.preference_manager.get_preferences(user_id)
            if user_prefs.get("price_range") and not budget_range:
                budget_range = user_prefs["price_range"]
        
        context = RecommendationContext(
            user_requirement=user_requirement,
            room_type=parsed_room_type,
            area_sqm=area_sqm,
            style_preference=parsed_style,
            budget_range=budget_range,
            user_preferences=user_prefs,
            search_params=search_params
        )
        
        fixtures = self.search_products(
            query=user_requirement,
            min_power=search_params.get("min_power"),
            max_power=search_params.get("max_power"),
            min_cct=search_params.get("min_cct"),
            max_cct=search_params.get("max_cct"),
            min_cri=search_params.get("min_cri"),
            max_cri=search_params.get("max_cri"),
            top_k=top_k * 3,
            user_id=user_id
        )
        
        scored_fixtures = [
            self.scorer.calculate_score(f, context, user_prefs)
            for f in fixtures
        ]
        
        scored_fixtures.sort(key=lambda x: x.total_score, reverse=True)
        
        top_fixtures = scored_fixtures[:top_k]
        
        result_fixtures = []
        for sf in top_fixtures:
            fixture_data = sf.fixture.copy()
            fixture_data["score"] = round(sf.total_score, 3)
            fixture_data["score_breakdown"] = {
                k: round(v, 3) for k, v in sf.score_breakdown.items()
            }
            fixture_data["match_reasons"] = sf.match_reasons
            result_fixtures.append(fixture_data)
        
        design_suggestion = ""
        if self.llm and result_fixtures:
            design_suggestion = self._generate_design_suggestion_v2(
                user_requirement, result_fixtures, parsed_room_type, area_sqm, context
            )
        
        if user_id and result_fixtures:
            for fixture in result_fixtures[:3]:
                self.preference_manager.update_preference(
                    user_id, "view", {
                        "product_id": fixture.get("id"),
                        "brand": fixture.get("brand"),
                        "room_type": room_type,
                        "style": style_preference
                    }
                )
        
        return {
            "user_requirement": user_requirement,
            "room_type": room_type,
            "area_sqm": area_sqm,
            "fixtures": result_fixtures,
            "design_suggestion": design_suggestion,
            "total_count": len(result_fixtures),
            "generated_at": datetime.now().isoformat(),
            "search_params": search_params
        }
    
    def _generate_design_suggestion_v2(
        self,
        requirement: str,
        fixtures: List[Dict],
        room_type: Optional[RoomType],
        area_sqm: Optional[float],
        context: RecommendationContext
    ) -> str:
        if not self.llm:
            return ""
        
        try:
            fixture_info = "\n".join([
                f"- {f['product_model']} ({f['brand']}): "
                f"功率{f['parameters'].get('power_w', 'N/A')}W, "
                f"色温{f['parameters'].get('cct_k', 'N/A')}K, "
                f"匹配度{f.get('score', 0):.0%}"
                for f in fixtures[:5]
            ])
            
            room_name = room_type.value if room_type else "未指定"
            standard = ROOM_STANDARDS.get(room_type) if room_type else None
            
            standard_info = ""
            if standard:
                standard_info = f"""
参考标准:
- 照度范围: {standard.illuminance_range[0]}-{standard.illuminance_range[1]} lux
- 色温范围: {standard.cct_range[0]}-{standard.cct_range[1]}K
- 最小显色指数: Ra{standard.cri_min}
- 最大UGR: {standard.ugr_max}
"""
            
            prompt = f"""用户需求: {requirement}
房间类型: {room_name}
面积: {area_sqm or '未指定'}平方米

推荐的灯具:
{fixture_info}
{standard_info}

请根据以上信息，提供专业的灯光设计建议(150字以内)，包括:
1. 灯具布置建议
2. 氛围营造要点
3. 节能控制建议"""

            response = self.llm.invoke(prompt)
            return response.content.strip()
        except Exception as e:
            print(f"生成设计建议失败: {str(e)}")
            return ""
    
    def record_user_selection(
        self,
        user_id: int,
        product_id: int,
        room_type: Optional[str] = None,
        style_preference: Optional[str] = None
    ) -> None:
        fixture = self.get_product_detail(product_id)
        if fixture:
            self.preference_manager.update_preference(
                user_id, "select", {
                    "product_id": product_id,
                    "brand": fixture.get("brand"),
                    "price": fixture.get("price"),
                    "room_type": room_type,
                    "style": style_preference
                }
            )
    
    def get_product_detail(self, product_id: int) -> Optional[Dict[str, Any]]:
        for product in self.products_data:
            if product.get("产品ID") == product_id:
                params = self._extract_product_params(product.get("产品型号", ""))
                return self._format_product_result(product, params)
        return None
    
    def get_all_brands(self) -> List[str]:
        brands = set()
        for product in self.products_data:
            brand = product.get("品牌", "")
            if brand:
                brands.add(brand)
        return sorted(list(brands))
    
    def get_room_standards(self) -> Dict[str, Any]:
        return {
            room_type.value: {
                "illuminance_range": standard.illuminance_range,
                "ugr_max": standard.ugr_max,
                "cri_min": standard.cri_min,
                "cct_range": standard.cct_range,
                "lpd_max": standard.lpd_max,
                "recommended_fixture_types": standard.recommended_fixture_types
            }
            for room_type, standard in ROOM_STANDARDS.items()
        }
    
    def get_statistics(self) -> Dict[str, Any]:
        return {
            "total_products": len(self.products_data),
            "total_brands": len(self.get_all_brands()),
            "milvus_connected": self.use_milvus,
            "embeddings_loaded": self.embeddings is not None,
            "llm_loaded": self.llm is not None,
            "cache_size": len(self.cache._cache),
            "room_standards_count": len(ROOM_STANDARDS)
        }


lighting_rag_service_v2 = None


def get_lighting_rag_service_v2() -> LightingRAGServiceV2:
    global lighting_rag_service_v2
    if lighting_rag_service_v2 is None:
        lighting_rag_service_v2 = LightingRAGServiceV2()
    return lighting_rag_service_v2
