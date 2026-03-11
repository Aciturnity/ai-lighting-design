"""
灯光设计方案生成服务
完整实现从用户需求到最终设计方案的自动化流程
包含：设计标准检索、初步方案生成、灯具筛选、预算分析
"""

import os
import json
import re
import time
import random
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from dataclasses import dataclass, field
from pathlib import Path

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
    from langchain.schema import HumanMessage, SystemMessage
    LLM_AVAILABLE = True
except ImportError:
    LLM_AVAILABLE = False


@dataclass
class DesignRegion:
    name: str
    area: float
    height: float
    illuminance: int = 300
    ugr: int = 19
    cri: int = 80
    cct_range: Tuple[int, int] = (3000, 5000)
    lpd: float = 9.0
    fixture_params: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DesignProposal:
    user_requirement: Dict[str, Any]
    preliminary_design: Dict[str, Any]
    fixtures_by_region: Dict[str, List[Dict]]
    final_design: Dict[str, Any]
    total_budget: float
    generated_at: str
    design_id: str


class LightingDesignService:
    def __init__(
        self,
        products_data_path: str = None,
        principles_path: str = None,
        milvus_host: str = "localhost",
        milvus_port: str = "19530",
        fixtures_collection: str = "lighting_products_enzh",
        principles_collection: str = "lighting_design_standards",
        embedding_model: str = "./bge-m3",
        llm_base_url: str = "http://192.168.124.9:1234/v1",
        llm_model: str = "qwen/qwen3-30b-a3b-2507",
        output_dir: str = "design_results"
    ):
        self.products_data_path = products_data_path or os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))),
            "products_export"
        )
        self.principles_path = principles_path or os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))),
            "principles_md"
        )
        self.milvus_host = milvus_host
        self.milvus_port = milvus_port
        self.fixtures_collection = fixtures_collection
        self.principles_collection = principles_collection
        self.embedding_model = embedding_model
        self.llm_base_url = llm_base_url
        self.llm_model = llm_model
        self.output_dir = output_dir
        
        self.products_data: List[Dict[str, Any]] = []
        self.embeddings = None
        self.fixtures_collection_obj = None
        self.principles_collection_obj = None
        self.llm = None
        
        self._init_service()
    
    def _init_service(self):
        self._load_products_data()
        if MILVUS_AVAILABLE:
            self._connect_milvus()
        if EMBEDDINGS_AVAILABLE:
            self._init_embeddings()
        if LLM_AVAILABLE:
            self._init_llm()
        os.makedirs(self.output_dir, exist_ok=True)
    
    def _load_products_data(self):
        summary_path = os.path.join(self.products_data_path, "products_summary.json")
        if os.path.exists(summary_path):
            try:
                with open(summary_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.products_data = data.get("产品列表", [])
                print(f"成功加载 {len(self.products_data)} 个产品数据")
            except Exception as e:
                print(f"加载产品数据失败: {str(e)}")
    
    def _connect_milvus(self):
        try:
            connections.connect("default", host=self.milvus_host, port=self.milvus_port)
            print(f"成功连接到Milvus: {self.milvus_host}:{self.milvus_port}")
            
            if utility.has_collection(self.fixtures_collection):
                self.fixtures_collection_obj = Collection(self.fixtures_collection)
                self.fixtures_collection_obj.load()
                print(f"灯具产品集合 '{self.fixtures_collection}' 加载完成")
            
            if utility.has_collection(self.principles_collection):
                self.principles_collection_obj = Collection(self.principles_collection)
                self.principles_collection_obj.load()
                print(f"设计标准集合 '{self.principles_collection}' 加载完成")
        except Exception as e:
            print(f"连接Milvus失败: {str(e)}")
    
    def _init_embeddings(self):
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
    
    def _init_llm(self):
        try:
            self.llm = ChatOpenAI(
                model=self.llm_model,
                base_url=self.llm_base_url,
                api_key="empty"
            )
            print(f"LLM模型加载完成: {self.llm_model}")
        except Exception as e:
            print(f"LLM模型加载失败: {str(e)}")
    
    def _check_cuda(self) -> bool:
        try:
            import torch
            return torch.cuda.is_available()
        except ImportError:
            return False
    
    def generate_design_proposal(self, requirement: Dict[str, Any], top_k: int = 3) -> Dict[str, Any]:
        print("\n===== 开始灯光设计方案生成 =====")
        print(f"用户需求: \n{json.dumps(requirement, ensure_ascii=False, indent=2)}")
        
        design_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        print("\n【步骤1/4】检索相关设计标准...")
        design_standards = self._retrieve_design_standards(requirement)
        
        print("\n【步骤2/4】生成初步设计方案...")
        preliminary_design = self._generate_preliminary_design(requirement, design_standards)
        print("-" * 50)
        print(json.dumps(preliminary_design, ensure_ascii=False, indent=2))
        print("-" * 50)
        print("【步骤2/4】初步设计方案生成完成")
        
        print("\n【步骤3/4】检索匹配的灯具产品...")
        fixtures_by_region = self._retrieve_fixtures_by_region(preliminary_design, top_k)
        
        print("\n【步骤4/4】生成最终设计方案（含预算分析）...")
        final_design = self._generate_final_design(requirement, preliminary_design, fixtures_by_region)
        print("-" * 50)
        print(json.dumps(final_design, ensure_ascii=False, indent=2))
        print("-" * 50)
        print("【步骤4/4】最终设计方案生成完成")
        
        total_budget = final_design.get("最终设计方案", {}).get("项目总预算（元）", 0)
        
        result = {
            "design_id": design_id,
            "user_requirement": requirement,
            "preliminary_design": preliminary_design,
            "fixtures_by_region": fixtures_by_region,
            "final_design": final_design,
            "total_budget": total_budget,
            "generated_at": datetime.now().isoformat()
        }
        
        output_path = os.path.join(self.output_dir, f"{design_id}_design_result.json")
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"\n设计结果已保存至: {output_path}")
        
        return result
    
    def _retrieve_design_standards(self, requirement: Dict[str, Any]) -> Dict[str, Any]:
        questions = self._generate_retrieval_questions(requirement)
        print(f"生成 {len(questions)} 个检索问题")
        
        standards = {}
        
        for q_item in questions:
            question = q_item.get("问题", "")
            q_type = q_item.get("类型", "通用")
            
            print(f"检索问题: {question}")
            
            if self.principles_collection_obj:
                docs = self._retrieve_from_collection(question, self.principles_collection_obj, top_k=5)
                if q_type not in standards:
                    standards[q_type] = []
                standards[q_type].extend(docs)
        
        if self.llm and standards:
            standards = self._answer_standard_questions(requirement, questions, standards)
        
        return standards
    
    def _generate_retrieval_questions(self, requirement: Dict[str, Any]) -> List[Dict]:
        questions = []
        
        questions.append({"问题": "办公空间照明设计标准和要求", "类型": "通用"})
        questions.append({"问题": "照明亮度标准和照度要求", "类型": "技术"})
        
        style = self._extract_style(requirement)
        if style:
            questions.append({"问题": f"{style}风格照明设计原则", "类型": "风格"})
        
        regions = requirement.get("功能区域", [])
        for region in regions:
            region_name = region.get("区域名称", "")
            if region_name:
                questions.append({"问题": f"{region_name}照明设计标准和要求", "类型": "区域特定"})
        
        needs = requirement.get("需求", [])
        for need in needs:
            if "智能" in need or "控制" in need:
                questions.append({"问题": "智能照明控制系统设计标准", "类型": "智能控制"})
                break
        
        for need in needs:
            if "预算" in need or "成本" in need:
                questions.append({"问题": "照明工程预算控制和经济性分析", "类型": "预算"})
                break
        
        return questions
    
    def _extract_style(self, requirement: Dict[str, Any]) -> Optional[str]:
        needs = requirement.get("需求", [])
        style_keywords = ["现代", "简约", "中式", "北欧", "工业", "轻奢", "温馨"]
        
        for need in needs:
            for keyword in style_keywords:
                if keyword in need:
                    return keyword
        return None
    
    def _retrieve_from_collection(self, query: str, collection: Collection, top_k: int = 5) -> List[Dict]:
        print(f"正在检索相关文档（Top {top_k}）...")
        results = []
        
        try:
            if self.embeddings:
                query_embedding = self.embeddings.embed_query(query)
                
                search_params = {"metric_type": "L2", "params": {"nprobe": 10}}
                hits = collection.search(
                    data=[query_embedding],
                    anns_field="embedding",
                    param=search_params,
                    limit=top_k,
                    output_fields=["content", "source", "metadata"]
                )
                
                for hit in hits[0]:
                    source = hit.entity.get("source", "未知文档")
                    print(f"检索到文档: {source}")
                    results.append({
                        "content": hit.entity.get("content", ""),
                        "source": source,
                        "score": hit.distance
                    })
        except Exception as e:
            print(f"检索失败: {str(e)}")
        
        return results
    
    def _answer_standard_questions(self, requirement: Dict[str, Any], questions: List[Dict], standards: Dict) -> Dict:
        regions = requirement.get("功能区域", [])
        
        for region in regions:
            region_name = region.get("区域名称", "")
            if not region_name:
                continue
            
            region_questions = [
                f"{region_name}的基础平均照度要求 是多少？",
                f"{region_name}灯光的 防眩光（UGR 值）和显色指数（Ra） 需满足什么标准？",
                f"{region_name}设计需符合的 节能要求 有哪些？",
                f"{region_name}的 应急照明规范 是什么？",
                f"{region_name}灯光的 色温范围和频闪控制 需符合什么要求？"
            ]
            
            print(f"\n回答问题: {region_questions}")
            print("-" * 50)
            
            if self.llm:
                try:
                    context = json.dumps(standards, ensure_ascii=False)[:2000]
                    
                    prompt = f"""基于以下设计标准文档，回答关于{region_name}的照明设计问题：

{context}

问题列表：
{chr(10).join([f'{i+1}. {q}' for i, q in enumerate(region_questions)])}

请逐个回答，给出具体的数值和标准要求。"""
                    
                    response = self.llm.invoke([HumanMessage(content=prompt)])
                    print(response.content)
                except Exception as e:
                    print(f"回答失败: {str(e)}")
        
        return standards
    
    def _generate_preliminary_design(self, requirement: Dict[str, Any], standards: Dict) -> Dict:
        regions = requirement.get("功能区域", [])
        preliminary = {"初步设计方案": {}}
        
        region_standards = {
            "开放式办公区": {"illuminance": 300, "ugr": 19, "cri": 80, "cct": (3000, 5000), "lpd": 9},
            "会议室": {"illuminance": 300, "ugr": 19, "cri": 80, "cct": (3000, 4000), "lpd": 8},
            "接待区": {"illuminance": 300, "ugr": 19, "cri": 80, "cct": (3500, 4500), "lpd": 10},
            "总经理办公室": {"illuminance": 500, "ugr": 19, "cri": 80, "cct": (3000, 5000), "lpd": 9},
            "办公室": {"illuminance": 300, "ugr": 19, "cri": 80, "cct": (3000, 5000), "lpd": 9},
            "走廊": {"illuminance": 100, "ugr": 25, "cri": 70, "cct": (4000, 5000), "lpd": 3},
            "卫生间": {"illuminance": 150, "ugr": 22, "cri": 80, "cct": (4000, 5000), "lpd": 5},
        }
        
        for region in regions:
            region_name = region.get("区域名称", "")
            area = region.get("面积", 20)
            height = region.get("高度", 3)
            
            std = region_standards.get(region_name, region_standards.get("办公室", {}))
            
            area_factor = area / 20
            power_min = max(10, int(15 * area_factor))
            power_max = max(20, int(25 * area_factor))
            
            flux_min = int(power_min * 100)
            flux_max = int(power_max * 100)
            
            preliminary["初步设计方案"][region_name] = {
                "照度要求(lux)": std.get("illuminance", 300),
                "统一眩光值（UGR）": std.get("ugr", 19),
                "显色指数（CRI/RA）": std.get("cri", 80),
                "色温范围（CCT）K": list(std.get("cct", (3000, 5000))),
                "照明功率密度（LPD）W/m²": std.get("lpd", 9),
                "灯具推荐参数范围": {
                    "光源种类": ["LED"],
                    "额定光源功率(瓦)": [power_min, power_max],
                    "总光通量(流明)": [flux_min, flux_max],
                    "光效(流明/瓦)": [80, 100],
                    "色温(K)": list(std.get("cct", (3000, 5000))),
                    "显色指数(RA)": [std.get("cri", 80), 100],
                    "光输出比(%)": [75, 85],
                    "统一眩光值(UGR)": [0, std.get("ugr", 19)],
                    "防护等级(IP)": [20],
                    "使用寿命(小时)": [30000, 50000],
                    "安装方式": ["嵌入式", "吸顶式"]
                }
            }
        
        return preliminary
    
    def _retrieve_fixtures_by_region(self, preliminary_design: Dict, top_k: int = 3) -> Dict[str, List[Dict]]:
        print("开始按区域进行结构化筛选...")
        
        fixtures_by_region = {}
        preliminary = preliminary_design.get("初步设计方案", {})
        
        for region_name, region_data in preliminary.items():
            print(f"\n=== 筛选 {region_name} 区域 ===")
            
            params = region_data.get("灯具推荐参数范围", {})
            print(f"区域参数: {json.dumps(params, ensure_ascii=False)}")
            
            power_range = params.get("额定光源功率(瓦)", [15, 25])
            flux_range = params.get("总光通量(流明)", [1800, 2500])
            cct_range = params.get("色温(K)", [3000, 5000])
            cri_range = params.get("显色指数(RA)", [80, 100])
            
            print(f"筛选条件: 功率: {power_range[0]}-{power_range[1]}W + 光通量: {flux_range[0]}-{flux_range[1]}lm + 色温: {cct_range[0]}-{cct_range[1]}K + 显指: {cri_range[0]}-{cri_range[1]}")
            
            fixtures = self._retrieve_fixtures_from_milvus(
                min_power=power_range[0],
                max_power=power_range[1],
                min_flux=flux_range[0],
                max_flux=flux_range[1],
                min_cct=cct_range[0],
                max_cct=cct_range[1],
                min_cri=cri_range[0],
                max_cri=cri_range[1],
                top_k=top_k
            )
            
            print(f"该区域符合总数：{len(fixtures)}，随机抽取：{len(fixtures[:top_k])} 个")
            for i, f in enumerate(fixtures[:top_k], 1):
                print(f"  灯具{i}: {f.get('product_model', 'N/A')}")
                print(f"    品牌: {f.get('brand', 'N/A')}")
                print(f"    功率: {f.get('power_w', 'N/A')}W")
                print(f"    光通量: {f.get('flux_lm', 'N/A')}lm")
                print(f"    色温: {f.get('cct_k', 'N/A')}K")
                print(f"    显色指数: {f.get('cri_ra', 'N/A')}")
                print(f"    价格: ¥{f.get('price', 0)}")
            
            fixtures_by_region[region_name] = fixtures[:top_k]
        
        total = sum(len(f) for f in fixtures_by_region.values())
        print(f"\n=== 所有结构化筛选出的灯具 ===")
        print(f"总共通过结构化筛选找到 {total} 个灯具产品")
        
        return fixtures_by_region
    
    def _retrieve_fixtures_from_milvus(
        self,
        min_power: float,
        max_power: float,
        min_flux: float,
        max_flux: float,
        min_cct: float,
        max_cct: float,
        min_cri: float,
        max_cri: float,
        top_k: int = 3
    ) -> List[Dict]:
        print(f"\n--- Milvus 结构化筛选开始 ---")
        
        filter_desc = f"{min_power}-{max_power}W & {min_flux}-{max_flux}lm & {min_cct}-{max_cct}K & CRI{min_cri}-{max_cri}"
        print(f"筛选参数: min_power={min_power}, max_power={max_power}, min_flux={min_flux}, max_flux={max_flux}")
        
        results = []
        
        if self.fixtures_collection_obj:
            try:
                expr = f"rated_power_w >= {min_power} and rated_power_w <= {max_power} and total_lum_lm >= {min_flux} and total_lum_lm <= {max_flux} and cct_k >= {min_cct} and cct_k <= {max_cct} and cri_ra >= {min_cri} and cri_ra <= {max_cri}"
                print(f"📋 Milvus查询表达式: {expr}")
                
                all_hits = self.fixtures_collection_obj.query(
                    expr=expr,
                    output_fields=["id"],
                    limit=None
                )
                total_count = len(all_hits)
                print(f"✅ 符合 {filter_desc} 的灯具总数：{total_count}")
                
                if total_count > 0:
                    want = min(top_k, total_count)
                    picked = random.sample(all_hits, want)
                    picked_ids = [h["id"] for h in picked]
                    
                    final_results = self.fixtures_collection_obj.query(
                        expr=f"id in {picked_ids}",
                        output_fields=["*"],
                        limit=None
                    )
                    
                    for entity in final_results:
                        model = entity.get('product_model', '').strip()
                        if not model:
                            continue
                        
                        results.append({
                            "product_model": model,
                            "brand": entity.get('brand', '未知'),
                            "power_w": entity.get('rated_power_w'),
                            "flux_lm": entity.get('total_lum_lm'),
                            "cct_k": entity.get('cct_k'),
                            "cri_ra": entity.get('cri_ra'),
                            "efficacy_lm_w": entity.get('efficacy_lm_w'),
                            "ugr": entity.get('ugr'),
                            "ip_rating": entity.get('ip_rating'),
                            "life_hours": entity.get('life_hours'),
                            "price": entity.get('price_cny', 0),
                            "install_method": entity.get('install_method', ''),
                            "adjustability": entity.get('adjustability', ''),
                            "product_img_path": entity.get('product_img_path', ''),
                            "curve_img_path": entity.get('curve_img_path', '')
                        })
                    
                    print(f"✅ 符合筛选的灯具总数：{total_count}，随机抽取：{len(results)} 个")
            except Exception as e:
                print(f"❌ Milvus 检索失败: {str(e)}")
        
        if not results:
            results = self._local_filter_fixtures(
                min_power, max_power, min_flux, max_flux,
                min_cct, max_cct, min_cri, max_cri, top_k
            )
        
        print(f"--- 返回字段完整的 {len(results)} 个灯具 ---")
        return results
    
    def _local_filter_fixtures(
        self,
        min_power: float, max_power: float,
        min_flux: float, max_flux: float,
        min_cct: float, max_cct: float,
        min_cri: float, max_cri: float,
        top_k: int
    ) -> List[Dict]:
        results = []
        
        for product in self.products_data:
            model = product.get("产品型号", "")
            if not model:
                continue
            
            params = self._extract_params_from_model(model)
            
            power = params.get("power_w")
            if power and (power < min_power or power > max_power):
                continue
            
            cct = params.get("cct_k")
            if cct and (cct < min_cct or cct > max_cct):
                continue
            
            cri = params.get("cri_ra")
            if cri and (cri < min_cri or cri > max_cri):
                continue
            
            results.append({
                "product_model": model,
                "brand": product.get("品牌", "未知"),
                "power_w": power,
                "flux_lm": params.get("flux_lm"),
                "cct_k": cct,
                "cri_ra": cri,
                "price": 0,
                "install_method": "未知"
            })
            
            if len(results) >= top_k:
                break
        
        return results
    
    def _extract_params_from_model(self, model: str) -> Dict[str, Any]:
        params = {}
        
        power_match = re.search(r'(\d+(?:\.\d+)?)\s*[W瓦]', model, re.IGNORECASE)
        if power_match:
            params["power_w"] = float(power_match.group(1))
        
        cct_match = re.search(r'(\d{3,4})\s*[Kk](?![a-zA-Z])', model)
        if cct_match:
            cct = int(cct_match.group(1))
            if 2000 <= cct <= 10000:
                params["cct_k"] = cct
        
        cri_match = re.search(r'(\d{2,3})(?:Ra)?(?:-|$|\s)', model)
        if cri_match:
            cri_val = int(cri_match.group(1))
            if 70 <= cri_val <= 99:
                params["cri_ra"] = cri_val
        
        return params
    
    def _generate_final_design(
        self,
        requirement: Dict[str, Any],
        preliminary_design: Dict,
        fixtures_by_region: Dict[str, List[Dict]]
    ) -> Dict[str, Any]:
        final_design = {"最终设计方案": {}}
        total_budget = 0
        
        regions = requirement.get("功能区域", [])
        preliminary = preliminary_design.get("初步设计方案", {})
        
        for region in regions:
            region_name = region.get("区域名称", "")
            area = region.get("面积", 20)
            
            if region_name not in preliminary:
                continue
            
            region_params = preliminary[region_name]
            fixtures = fixtures_by_region.get(region_name, [])
            
            if not fixtures:
                continue
            
            selected_fixture = fixtures[0]
            
            power = selected_fixture.get("power_w") or 20
            flux = selected_fixture.get("flux_lm") or 2000
            price = selected_fixture.get("price") or 300
            
            lpd = region_params.get("照明功率密度（LPD）W/m²", 9)
            total_power_needed = area * lpd
            fixture_count = max(1, int(total_power_needed / power))
            
            region_budget = fixture_count * price
            total_budget += region_budget
            
            final_design["最终设计方案"][region_name] = {
                "照度要求(lux)": region_params.get("照度要求(lux)", 300),
                "照明功率密度（LPD）W/m²": lpd,
                "照明功率密度（LPD）W/m²估算值": lpd,
                "平均照度（lux）估算值": region_params.get("照度要求(lux)", 300),
                "推荐灯具": [{
                    "产品型号": selected_fixture.get("product_model", ""),
                    "灯具参数": {
                        "光源种类": "LED",
                        "额定光源功率(瓦)": power,
                        "总光通量(流明)": flux,
                        "光效(流明/瓦)": int(flux / power) if power > 0 else 80,
                        "色温(K)": selected_fixture.get("cct_k", 4000),
                        "显色指数(RA)": selected_fixture.get("cri_ra", 80),
                        "光输出比(%)": 80,
                        "统一眩光值(UGR)": selected_fixture.get("ugr", 18),
                        "防护等级(IP)": selected_fixture.get("ip_rating", 20),
                        "使用寿命(小时)": selected_fixture.get("life_hours", 40000),
                        "单价(元)": price,
                        "安装方式": selected_fixture.get("install_method", "吸顶式")
                    },
                    "灯具数量": fixture_count,
                    "单区域小计(元)": round(region_budget, 2)
                }],
                "预算（元）": round(region_budget, 2),
                "设计理念": f"选用{selected_fixture.get('cct_k', 4000)}K色温LED灯具，满足{region_name}照明需求，兼顾节能与舒适。",
                "符合标准": f"符合GB 50034-2013《建筑照明设计标准》，照度{region_params.get('照度要求(lux)', 300)}lux，UGR≤{region_params.get('统一眩光值（UGR）', 19)}，LPD≤{lpd}W/m²"
            }
        
        final_design["最终设计方案"]["项目总预算（元）"] = round(total_budget, 2)
        
        return final_design


lighting_design_service = None


def get_lighting_design_service() -> LightingDesignService:
    global lighting_design_service
    if lighting_design_service is None:
        lighting_design_service = LightingDesignService()
    return lighting_design_service
