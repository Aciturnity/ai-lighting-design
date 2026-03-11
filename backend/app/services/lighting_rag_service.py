"""
灯具RAG推荐服务模块
基于products_export数据实现智能灯具推荐
"""

import os
import json
import re
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
import numpy as np
from datetime import datetime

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


class LightingRAGService:
    """灯具RAG推荐服务"""
    
    def __init__(
        self,
        products_data_path: str = None,
        milvus_host: str = "localhost",
        milvus_port: str = "19530",
        collection_name: str = "lighting_products_enzh",
        embedding_model: str = "./bge-m3",
        llm_base_url: str = "http://192.168.124.9:1234/v1",
        llm_model: str = "qwen/qwen3-30b-a3b-2507",
        use_milvus: bool = True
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
        top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """
        搜索灯具产品
        
        Args:
            query: 搜索关键词
            min_power: 最小功率(W)
            max_power: 最大功率(W)
            min_flux: 最小光通量(lm)
            max_flux: 最大光通量(lm)
            min_cct: 最小色温(K)
            max_cct: 最大色温(K)
            min_cri: 最小显色指数
            max_cri: 最大显色指数
            brand: 品牌筛选
            top_k: 返回数量
            
        Returns:
            匹配的灯具产品列表
        """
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
        
        results = results[:top_k]
        return results
    
    def _extract_product_params(self, model_name: str) -> Dict[str, Any]:
        """从产品型号中提取参数"""
        params = {
            "power_w": None,
            "flux_lm": None,
            "cct_k": None,
            "cri_ra": None,
            "beam_angle": None
        }
        
        power_match = re.search(r'(\d+(?:\.\d+)?)\s*[W瓦]', model_name, re.IGNORECASE)
        if power_match:
            params["power_w"] = float(power_match.group(1))
        
        cct_match = re.search(r'(\d{3,4})\s*[Kk]', model_name)
        if cct_match:
            params["cct_k"] = int(cct_match.group(1))
        
        angle_match = re.search(r'(\d+(?:\.\d+)?)\s*[°度]', model_name)
        if angle_match:
            params["beam_angle"] = float(angle_match.group(1))
        
        cri_match = re.search(r'(\d{2,3})(?:Ra)?(?:-|$|\s)', model_name)
        if cri_match:
            cri_val = int(cri_match.group(1))
            if 70 <= cri_val <= 99:
                params["cri_ra"] = cri_val
        
        return params
    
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
        """检查参数是否匹配"""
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
        """语义匹配"""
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
        """格式化产品结果"""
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
        """获取产品图片URL"""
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
        top_k: int = 5
    ) -> Dict[str, Any]:
        """
        基于用户需求智能推荐灯具
        
        Args:
            user_requirement: 用户需求描述
            room_type: 房间类型
            area_sqm: 面积(平方米)
            style_preference: 风格偏好
            budget_range: 预算范围(元)
            top_k: 推荐数量
            
        Returns:
            推荐结果，包含灯具列表和设计建议
        """
        search_params = self._parse_user_requirement(user_requirement)
        
        if room_type:
            search_params["room_type"] = room_type
        if area_sqm:
            search_params["area_sqm"] = area_sqm
        if style_preference:
            search_params["style"] = style_preference
        
        fixtures = self.search_products(
            query=user_requirement,
            min_power=search_params.get("min_power"),
            max_power=search_params.get("max_power"),
            min_cct=search_params.get("min_cct"),
            max_cct=search_params.get("max_cct"),
            top_k=top_k * 2
        )
        
        if self.llm:
            fixtures = self._rank_with_llm(user_requirement, fixtures)
        
        fixtures = fixtures[:top_k]
        
        design_suggestion = ""
        if self.llm and fixtures:
            design_suggestion = self._generate_design_suggestion(
                user_requirement, fixtures, room_type, area_sqm
            )
        
        return {
            "user_requirement": user_requirement,
            "room_type": room_type,
            "area_sqm": area_sqm,
            "fixtures": fixtures,
            "design_suggestion": design_suggestion,
            "total_count": len(fixtures),
            "generated_at": datetime.now().isoformat()
        }
    
    def _parse_user_requirement(self, requirement: str) -> Dict[str, Any]:
        """解析用户需求"""
        params = {}
        
        power_match = re.search(r'(\d+(?:\.\d+)?)\s*[W瓦]', requirement, re.IGNORECASE)
        if power_match:
            power = float(power_match.group(1))
            params["min_power"] = power * 0.8
            params["max_power"] = power * 1.2
        
        cct_match = re.search(r'(\d{3,4})\s*[Kk]', requirement)
        if cct_match:
            cct = int(cct_match.group(1))
            params["min_cct"] = cct - 200
            params["max_cct"] = cct + 200
        
        warm_keywords = ["暖光", "暖色", "温馨", "warm"]
        cool_keywords = ["冷光", "冷色", "白光", "cool", " daylight"]
        
        if any(kw in requirement.lower() for kw in warm_keywords):
            params["min_cct"] = 2700
            params["max_cct"] = 3500
        elif any(kw in requirement.lower() for kw in cool_keywords):
            params["min_cct"] = 4000
            params["max_cct"] = 6500
        
        return params
    
    def _rank_with_llm(self, requirement: str, fixtures: List[Dict]) -> List[Dict]:
        """使用LLM对推荐结果进行排序"""
        if not self.llm or not fixtures:
            return fixtures
        
        try:
            fixture_descriptions = [
                f"{i+1}. {f['product_model']} - {f['brand']} - "
                f"功率:{f['parameters'].get('power_w', 'N/A')}W, "
                f"色温:{f['parameters'].get('cct_k', 'N/A')}K"
                for i, f in enumerate(fixtures[:10])
            ]
            
            prompt = f"""用户需求: {requirement}

候选灯具列表:
{chr(10).join(fixture_descriptions)}

请根据用户需求，对上述灯具进行相关性排序。返回最匹配的灯具序号列表，用逗号分隔。
例如: 3,1,5,2,4

只返回序号，不要其他内容。"""

            response = self.llm.invoke(prompt)
            ranking_str = response.content.strip()
            
            ranking = [int(x.strip()) - 1 for x in ranking_str.split(",") if x.strip().isdigit()]
            
            ranked_fixtures = []
            for idx in ranking:
                if 0 <= idx < len(fixtures):
                    ranked_fixtures.append(fixtures[idx])
            
            for f in fixtures:
                if f not in ranked_fixtures:
                    ranked_fixtures.append(f)
            
            return ranked_fixtures
        except Exception as e:
            print(f"LLM排序失败: {str(e)}")
            return fixtures
    
    def _generate_design_suggestion(
        self,
        requirement: str,
        fixtures: List[Dict],
        room_type: Optional[str],
        area_sqm: Optional[float]
    ) -> str:
        """生成设计建议"""
        if not self.llm:
            return ""
        
        try:
            fixture_info = "\n".join([
                f"- {f['product_model']} ({f['brand']}): "
                f"功率{f['parameters'].get('power_w', 'N/A')}W, "
                f"色温{f['parameters'].get('cct_k', 'N/A')}K"
                for f in fixtures[:5]
            ])
            
            prompt = f"""用户需求: {requirement}
房间类型: {room_type or '未指定'}
面积: {area_sqm or '未指定'}平方米

推荐的灯具:
{fixture_info}

请根据以上信息，提供简短的灯光设计建议(100字以内)，包括灯具布置和氛围营造建议。"""

            response = self.llm.invoke(prompt)
            return response.content.strip()
        except Exception as e:
            print(f"生成设计建议失败: {str(e)}")
            return ""
    
    def get_product_detail(self, product_id: int) -> Optional[Dict[str, Any]]:
        """获取产品详情"""
        for product in self.products_data:
            if product.get("产品ID") == product_id:
                params = self._extract_product_params(product.get("产品型号", ""))
                return self._format_product_result(product, params)
        return None
    
    def get_all_brands(self) -> List[str]:
        """获取所有品牌列表"""
        brands = set()
        for product in self.products_data:
            brand = product.get("品牌", "")
            if brand:
                brands.add(brand)
        return sorted(list(brands))
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取产品统计信息"""
        return {
            "total_products": len(self.products_data),
            "total_brands": len(self.get_all_brands()),
            "milvus_connected": self.use_milvus,
            "embeddings_loaded": self.embeddings is not None,
            "llm_loaded": self.llm is not None
        }


lighting_rag_service = None


def get_lighting_rag_service() -> LightingRAGService:
    """获取灯具RAG服务实例"""
    global lighting_rag_service
    if lighting_rag_service is None:
        lighting_rag_service = LightingRAGService()
    return lighting_rag_service
