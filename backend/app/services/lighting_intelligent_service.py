"""
灯具智能推荐服务 - 完整版
按照light_design_RAG_system-lml(1).ipynb的步骤实现
使用FAISS替代Milvus，LLM参与所有步骤
"""

import os
import json
import re
import time
import random
import pickle
from typing import List, Dict, Any, Optional, Generator, Callable
from datetime import datetime
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False
    print("警告: faiss未安装，向量检索功能不可用")

try:
    from langchain_community.embeddings import HuggingFaceBgeEmbeddings
    EMBEDDINGS_AVAILABLE = True
except ImportError:
    EMBEDDINGS_AVAILABLE = False
    print("警告: HuggingFaceBgeEmbeddings未安装")

try:
    from langchain_openai import ChatOpenAI
    from langchain_core.messages import HumanMessage, SystemMessage
    LLM_AVAILABLE = True
except ImportError:
    LLM_AVAILABLE = False
    print("警告: langchain_openai未安装，LLM功能不可用")

try:
    from langchain.text_splitter import RecursiveCharacterTextSplitter
    from langchain_core.documents import Document
    LANGCHAIN_AVAILABLE = True
except ImportError:
    try:
        from langchain_text_splitters import RecursiveCharacterTextSplitter
        from langchain_core.documents import Document
        LANGCHAIN_AVAILABLE = True
    except ImportError:
        LANGCHAIN_AVAILABLE = False
        print("警告: langchain文档处理模块未安装")


class LightingIntelligentService:
    """灯具智能推荐服务 - 完整版"""
    
    _instance = None
    _initialized = False
    
    @classmethod
    def reset_instance(cls):
        """重置单例实例"""
        cls._instance = None
        cls._initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if LightingIntelligentService._initialized:
            return
        
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        
        self.paddleocr_data_path = os.path.join(base_dir, "paddleOCR_output")
        self.products_data_path = os.path.join(base_dir, "light_products")
        self.design_docs_dir = os.path.join(base_dir, "规范标准md")
        self.embedding_model = os.path.join(base_dir, "bge-m3")
        self.llm_base_url = "https://dashscope.aliyuncs.com/compatible-mode/v1"
        self.llm_model = "qwen-plus"
        self.llm_api_key = "sk-88661c33f20d491295400a4ef2a4cf3b"
        
        self.faiss_index_path = r"D:\lighting_faiss_index"
        
        self.products_data: List[Dict[str, Any]] = []
        self.design_documents: List[Document] = []
        self.embeddings = None
        self.llm = None
        
        self.fixture_index = None
        self.fixture_metadata: List[Dict] = []
        
        self.design_index = None
        self.design_texts: List[str] = []
        self.design_metadata: List[Dict] = []
        
        self.output_callback = None
        self.selected_fixtures = []
        self.design_standards = []
        self.initial_design = None
        self.final_design = None
        
        print("=" * 50)
        print("开始初始化灯具智能推荐服务...")
        print("=" * 50)
        
        self._init_service()
        
        LightingIntelligentService._initialized = True
        print("=" * 50)
        print("灯具智能推荐服务初始化完成")
        print("=" * 50)
    
    def _init_service(self):
        """初始化服务"""
        print("\n[1/4] 加载产品数据...")
        self._load_products_data()
        
        print("\n[2/4] 初始化嵌入模型...")
        if EMBEDDINGS_AVAILABLE:
            self._init_embeddings()
        else:
            print("嵌入模型不可用，跳过")
        
        print("\n[3/4] 初始化大语言模型...")
        if LLM_AVAILABLE:
            self._init_llm()
        else:
            print("LLM不可用，跳过")
        
        print("\n[4/4] 初始化向量索引...")
        self._init_fixture_index()
        self._init_design_standards_index()
    
    def _load_products_data(self):
        """加载产品数据 - 从light_products文件夹加载"""
        if not os.path.exists(self.products_data_path):
            print(f"产品数据目录不存在: {self.products_data_path}")
            self.products_data = []
            return
        
        print(f"正在从 {self.products_data_path} 加载产品数据...")
        
        loaded_count = 0
        for filename in os.listdir(self.products_data_path):
            if not filename.lower().endswith('.json'):
                continue
            
            file_path = os.path.join(self.products_data_path, filename)
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                basic_info = data.get("产品基础信息", {})
                physical = data.get("物理特性", {})
                optical = data.get("光学特性", {})
                protection = data.get("防护与寿命", {})
                dimensions = physical.get("形状与尺寸(毫米)", {})
                
                product = {
                    "产品ID": len(self.products_data) + 1,
                    "产品型号": basic_info.get("产品型号", ""),
                    "产品编号": basic_info.get("产品编号", ""),
                    "品牌": basic_info.get("品牌", ""),
                    "价格": basic_info.get("价格", 0),
                    "说明": basic_info.get("说明", ""),
                    "光源种类": optical.get("光源种类", ""),
                    "额定光源功率(瓦)": self._parse_float(optical.get("额定光源功率(瓦)", "")),
                    "总光通量(流明)": self._parse_float(optical.get("总光通量(流明)", "")),
                    "光效(流明/瓦)": self._parse_float(optical.get("光效(流明/瓦)", "")),
                    "色温(K)": self._parse_float(optical.get("色温(K)", "")),
                    "显色指数(RA)": self._parse_float(optical.get("显色指数(RA)", "")),
                    "光输出比(%)": self._parse_float(optical.get("光输出比(%)", "")),
                    "统一眩光值(UGR)": self._parse_float(optical.get("统一眩光值(UGR)", "")),
                    "安装方式": physical.get("安装方式", ""),
                    "可调性": physical.get("可调性", ""),
                    "外壳材质": physical.get("外壳材质", ""),
                    "防护等级(IP)": protection.get("防护等级(IP)", ""),
                    "使用寿命(小时)": protection.get("使用寿命(小时)", ""),
                    "长度": dimensions.get("长度", ""),
                    "宽度": dimensions.get("宽度", ""),
                    "高度": dimensions.get("高度", ""),
                    "源文件": filename.replace('.json', ''),
                    "文件ID": filename.replace('.json', '')
                }
                
                self.products_data.append(product)
                loaded_count += 1
                
            except Exception as e:
                print(f"加载文件失败 {filename}: {e}")
                continue
        
        print(f"成功加载 {loaded_count} 个产品数据")
    
    def _parse_float(self, value) -> Optional[float]:
        """解析浮点数"""
        if value is None or value == "":
            return None
        try:
            return float(str(value).replace(',', ''))
        except:
            return None
    
    def _init_embeddings(self):
        """初始化嵌入模型"""
        os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'
        
        try:
            from sentence_transformers import SentenceTransformer
            
            device = "cuda" if self._check_cuda() else "cpu"
            
            if os.path.exists(self.embedding_model):
                print(f"从本地路径加载嵌入模型: {self.embedding_model}")
                self.embedding_model_obj = SentenceTransformer(self.embedding_model, device=device)
                self.embeddings = self._create_embeddings_wrapper()
            else:
                print(f"本地模型不存在，尝试从HuggingFace下载: BAAI/bge-m3")
                self.embedding_model_obj = SentenceTransformer("BAAI/bge-m3", device=device)
                self.embeddings = self._create_embeddings_wrapper()
            
            print(f"嵌入模型加载完成 (设备: {device})")
        except Exception as e:
            print(f"嵌入模型加载失败: {str(e)}")
            import traceback
            traceback.print_exc()
            self.embeddings = None
    
    def _create_embeddings_wrapper(self):
        """创建嵌入模型包装器"""
        model = self.embedding_model_obj
        
        class EmbeddingsWrapper:
            def __init__(self, model):
                self.model = model
            
            def embed_documents(self, texts):
                return self.model.encode(texts, normalize_embeddings=True).tolist()
            
            def embed_query(self, text):
                return self.model.encode(text, normalize_embeddings=True).tolist()
        
        return EmbeddingsWrapper(model)
    
    def _init_llm(self):
        """初始化大语言模型"""
        try:
            self.llm = ChatOpenAI(
                model=self.llm_model,
                base_url=self.llm_base_url,
                api_key=self.llm_api_key,
                temperature=0.7
            )
            print(f"LLM模型加载完成: {self.llm_model}")
            print(f"LLM API地址: {self.llm_base_url}")
            
            test_response = self.llm.invoke([HumanMessage(content="你好")])
            print(f"LLM测试成功: {test_response.content[:50]}...")
        except Exception as e:
            print(f"LLM模型加载失败: {str(e)}")
            import traceback
            traceback.print_exc()
            self.llm = None
    
    def _check_cuda(self) -> bool:
        """检查CUDA是否可用"""
        try:
            import torch
            return torch.cuda.is_available()
        except ImportError:
            return False
    
    def _init_fixture_index(self):
        """初始化灯具FAISS索引"""
        if not FAISS_AVAILABLE or not self.embeddings:
            print("FAISS或嵌入模型不可用，跳过灯具索引")
            return
        
        self.faiss_index_path = os.path.abspath(self.faiss_index_path)
        
        try:
            os.makedirs(self.faiss_index_path, exist_ok=True)
        except Exception as e:
            print(f"创建FAISS索引目录失败: {str(e)}")
            self.faiss_index_path = os.path.join(os.path.expanduser("~"), "lighting_faiss_index")
            os.makedirs(self.faiss_index_path, exist_ok=True)
        
        fixture_index_file = os.path.join(self.faiss_index_path, "fixture_index.faiss")
        fixture_meta_file = os.path.join(self.faiss_index_path, "fixture_meta.pkl")
        
        print(f"FAISS索引路径: {self.faiss_index_path}")
        
        if os.path.exists(fixture_index_file) and os.path.exists(fixture_meta_file):
            print("加载已存在的灯具FAISS索引...")
            try:
                self.fixture_index = faiss.read_index(fixture_index_file)
                with open(fixture_meta_file, 'rb') as f:
                    self.fixture_metadata = pickle.load(f)
                print(f"灯具FAISS索引加载完成，共 {self.fixture_index.ntotal} 个向量")
                return
            except Exception as e:
                print(f"加载灯具FAISS索引失败: {str(e)}，将重新创建")
        
        if not self.products_data:
            print("无法创建灯具索引：缺少产品数据")
            return
        
        print("创建新的灯具FAISS索引...")
        
        texts = []
        self.fixture_metadata = []
        
        for product in self.products_data:
            model = product.get("产品型号", "")
            if not model:
                continue
            
            brand = product.get("品牌", "")
            power = product.get("额定光源功率(瓦)", "")
            flux = product.get("总光通量(流明)", "")
            cct = product.get("色温(K)", "")
            cri = product.get("显色指数(RA)", "")
            
            text = f"{model} {brand} {power}W {flux}lm {cct}K CRI{cri}"
            texts.append(text)
            self.fixture_metadata.append(product)
        
        if not texts:
            return
        
        print(f"生成 {len(texts)} 个灯具嵌入向量...")
        embedding_vectors = self.embeddings.embed_documents(texts)
        embedding_vectors = np.array(embedding_vectors, dtype=np.float32)
        
        dimension = embedding_vectors.shape[1]
        self.fixture_index = faiss.IndexFlatL2(dimension)
        self.fixture_index.add(embedding_vectors)
        
        faiss.write_index(self.fixture_index, fixture_index_file)
        with open(fixture_meta_file, 'wb') as f:
            pickle.dump(self.fixture_metadata, f)
        
        print(f"灯具FAISS索引创建完成，共 {self.fixture_index.ntotal} 个向量")
    
    def _init_design_standards_index(self):
        """初始化设计标准FAISS索引"""
        if not LANGCHAIN_AVAILABLE or not self.embeddings:
            print("LangChain或嵌入模型不可用，跳过设计标准索引")
            return
        
        try:
            os.makedirs(self.faiss_index_path, exist_ok=True)
        except Exception as e:
            print(f"创建FAISS索引目录失败: {str(e)}")
        
        design_index_file = os.path.join(self.faiss_index_path, "design_index.faiss")
        design_meta_file = os.path.join(self.faiss_index_path, "design_meta.pkl")
        
        if os.path.exists(design_index_file) and os.path.exists(design_meta_file):
            print("加载已存在的设计标准FAISS索引...")
            try:
                self.design_index = faiss.read_index(design_index_file)
                with open(design_meta_file, 'rb') as f:
                    data = pickle.load(f)
                    self.design_texts = data['texts']
                    self.design_metadata = data['metadata']
                    self.design_documents = [
                        Document(page_content=t, metadata=m)
                        for t, m in zip(self.design_texts, self.design_metadata)
                    ]
                print(f"设计标准FAISS索引加载完成，共 {self.design_index.ntotal} 个向量")
                return
            except Exception as e:
                print(f"加载设计标准FAISS索引失败: {str(e)}，将重新创建")
        
        if not os.path.exists(self.design_docs_dir):
            print(f"设计标准文档目录不存在: {self.design_docs_dir}")
            return
        
        print("创建新的设计标准FAISS索引...")
        
        all_docs = []
        for filename in os.listdir(self.design_docs_dir):
            if filename.lower().endswith(('.md', '.markdown')):
                file_path = os.path.join(self.design_docs_dir, filename)
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                    doc = Document(page_content=content, metadata={'source': filename})
                    all_docs.append(doc)
                    print(f"已加载: {filename}")
                except Exception as e:
                    print(f"加载 {filename} 失败: {str(e)}")
        
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=50,
            length_function=len
        )
        
        self.design_documents = text_splitter.split_documents(all_docs)
        print(f"文档加载完成: {len(self.design_documents)} 个片段")
        
        if not self.design_documents:
            return
        
        self.design_texts = [doc.page_content for doc in self.design_documents]
        self.design_metadata = [doc.metadata for doc in self.design_documents]
        
        print("生成设计标准嵌入向量...")
        embedding_vectors = self.embeddings.embed_documents(self.design_texts)
        embedding_vectors = np.array(embedding_vectors, dtype=np.float32)
        
        dimension = embedding_vectors.shape[1]
        self.design_index = faiss.IndexFlatL2(dimension)
        self.design_index.add(embedding_vectors)
        
        faiss.write_index(self.design_index, design_index_file)
        with open(design_meta_file, 'wb') as f:
            pickle.dump({
                'texts': self.design_texts,
                'metadata': self.design_metadata
            }, f)
        
        print(f"设计标准FAISS索引创建完成，共 {self.design_index.ntotal} 个向量")
    
    def set_output_callback(self, callback: Callable[[str], None]):
        """设置输出回调函数"""
        self.output_callback = callback
    
    def _output(self, message: str):
        """输出消息"""
        if self.output_callback:
            self.output_callback(message)
        print(message)
    
    def _generate_questions_for_retrieval(self, requirement: Dict) -> List[Dict]:
        """根据用户需求生成检索问题列表"""
        questions = []
        
        questions.append({
            "问题": "办公空间照明设计标准和要求",
            "类型": "通用"
        })
        
        questions.append({
            "问题": "照明亮度标准和照度要求",
            "类型": "通用"
        })
        
        regions = requirement.get("功能区域", [])
        for region in regions:
            region_name = region.get("区域名称", "")
            if region_name:
                questions.append({
                    "问题": f"{region_name}的基础平均照度要求是多少？",
                    "类型": "区域"
                })
                questions.append({
                    "问题": f"{region_name}灯光的防眩光（UGR值）和显色指数（Ra）需满足什么标准？",
                    "类型": "区域"
                })
                questions.append({
                    "问题": f"{region_name}设计需符合的节能要求有哪些？（含功率密度LPD限值、灯具能效等级、智能节能控制等）",
                    "类型": "区域"
                })
                questions.append({
                    "问题": f"{region_name}的应急照明规范是什么？",
                    "类型": "区域"
                })
                questions.append({
                    "问题": f"{region_name}灯光的色温范围和频闪控制需符合什么要求？",
                    "类型": "区域"
                })
        
        return questions
    
    def retrieve_design_standards(self, query: str, top_k: int = 5) -> List[Dict]:
        """检索设计标准"""
        if not self.design_index or self.design_index.ntotal == 0:
            return []
        
        query_embedding = self.embeddings.embed_query(query)
        query_embedding = np.array([query_embedding], dtype=np.float32)
        
        distances, indices = self.design_index.search(query_embedding, top_k)
        
        results = []
        for i, idx in enumerate(indices[0]):
            if idx < len(self.design_documents):
                doc = self.design_documents[idx]
                results.append({
                    "content": doc.page_content,
                    "source": doc.metadata.get("source", "未知文档"),
                    "distance": float(distances[0][i])
                })
        
        return results
    
    def search_fixtures_by_params(
        self,
        min_power: float = None,
        max_power: float = None,
        min_flux: float = None,
        max_flux: float = None,
        min_cct: float = None,
        max_cct: float = None,
        min_cri: float = None,
        max_cri: float = None,
        light_source: str = None,
        installation_method: str = None,
        top_k: int = 10
    ) -> Dict[str, Any]:
        """按参数搜索灯具 - 返回包含总数和结果"""
        results = []
        
        for product in self.products_data:
            model = product.get("产品型号", "")
            if not model or model == "LuminaireFinder":
                continue
            
            power = product.get("额定光源功率(瓦)")
            if power is not None:
                if min_power is not None and power < min_power:
                    continue
                if max_power is not None and power > max_power:
                    continue
            elif min_power is not None or max_power is not None:
                continue
            
            flux = product.get("总光通量(流明)")
            if flux is not None:
                if min_flux is not None and flux < min_flux:
                    continue
                if max_flux is not None and flux > max_flux:
                    continue
            elif min_flux is not None or max_flux is not None:
                continue
            
            cct = product.get("色温(K)")
            if cct is not None:
                if min_cct is not None and cct < min_cct:
                    continue
                if max_cct is not None and cct > max_cct:
                    continue
            elif min_cct is not None or max_cct is not None:
                continue
            
            cri = product.get("显色指数(RA)")
            if cri is not None:
                if min_cri is not None and cri < min_cri:
                    continue
                if max_cri is not None and cri > max_cri:
                    continue
            elif min_cri is not None or max_cri is not None:
                continue
            
            if light_source:
                product_light_source = product.get("光源种类", "")
                if not product_light_source or light_source not in product_light_source:
                    continue
            
            if installation_method:
                product_installation = product.get("安装方式", "")
                if not product_installation or installation_method not in product_installation:
                    continue
            
            results.append({
                "product_model": model,
                "brand": product.get("品牌", "未知"),
                "power_w": power,
                "flux_lm": flux,
                "cct_k": cct,
                "cri_ra": cri,
                "price": product.get("价格", 0),
                "product_id": product.get("产品ID"),
                "file_id": product.get("文件ID", ""),
                "installation_method": product.get("安装方式", ""),
                "adjustability": product.get("可调性", ""),
                "light_source": product.get("光源种类", ""),
                "source_file": product.get("源文件", "")
            })
        
        total_count = len(results)
        sampled_results = random.sample(results, min(top_k, total_count)) if total_count > 0 else []
        
        return {
            "total_count": total_count,
            "sampled_count": len(sampled_results),
            "fixtures": sampled_results
        }
    
    def _answer_question_with_llm(self, question: str, docs: List[Dict]) -> str:
        """使用LLM回答问题"""
        if not self.llm:
            return "大模型未加载，无法回答问题"
        
        context = "\n\n".join([d['content'] for d in docs[:5]])
        
        system_prompt = """你是专业的灯光设计顾问，基于以下参考文档，简洁明了地回答用户的问题。
要求：
1. 直接回答问题，不要复述问题
2. 引用具体的标准数值和条款
3. 如果参考文档中没有相关信息，说明"参考文档中未找到相关信息"
4. 回答要专业、准确"""

        prompt = f"""【参考文档】
{context}

【问题】
{question}

请基于参考文档回答问题："""

        try:
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=prompt)
            ]
            response = self.llm.invoke(messages)
            return response.content
        except Exception as e:
            return f"回答生成失败: {str(e)}"
    
    def _generate_preliminary_design_with_llm(self, requirement: Dict, design_context: str) -> Dict:
        """使用LLM生成初步设计方案"""
        if not self.llm:
            self._output("大模型未加载，使用默认方案")
            return self._generate_default_preliminary_design(requirement)
        
        user_requirement = json.dumps(requirement, ensure_ascii=False, indent=2)
        
        system_prompt = """你是一个专业的灯光设计师，请根据用户需求和参考文档，生成初步设计方案。

## 强制 JSON 结构（缺一不可） ##
{
    "初步设计方案": {
        "区域名称1": {
            "照度要求(lux)": 数字,
            "统一眩光值（UGR）": 数字,
            "显色指数（CRI/RA）": 数字,
            "色温范围（CCT）K": [最小值, 最大值],
            "照明功率密度（LPD）W/m²": 数字,
            "灯具推荐参数范围": {
                "光源种类": ["LED"],
                "额定光源功率(瓦)": [最小值, 最大值],
                "总光通量(流明)": [最小值, 最大值],
                "光效(流明/瓦)": [80, 100],
                "色温(K)": [最小值, 最大值],
                "显色指数(RA)": [最小值, 最大值],
                "光输出比(%)": [75, 85],
                "统一眩光值(UGR)": [0, 19],
                "防护等级(IP)": [20],
                "使用寿命(小时)": [30000, 50000],
                "安装方式": ["嵌入式", "吸顶式"]
            }
        }
    }
}

## 设计原则 ##
1. 照度要求参考GB 50034-2013《建筑照明设计标准》
2. 办公区域一般照度300-500lux，UGR≤19
3. 会议室照度300lux，UGR≤19
4. 走廊照度100-150lux
5. 色温建议3000-5000K
6. 显色指数Ra≥80

请只返回JSON格式的结果，不要包含其他说明文字。"""

        prompt = f"""【用户需求】
{user_requirement}

【参考文档】
{design_context}

请根据以上信息生成初步设计方案（JSON格式）："""

        try:
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=prompt)
            ]
            response = self.llm.invoke(messages)
            result_text = response.content
            
            json_match = re.search(r'\{[\s\S]*"初步设计方案"[\s\S]*\}', result_text)
            if json_match:
                return json.loads(json_match.group(0))
            else:
                return self._generate_default_preliminary_design(requirement)
        except Exception as e:
            self._output(f"LLM生成初步设计方案失败: {str(e)}")
            return self._generate_default_preliminary_design(requirement)
    
    def _generate_default_preliminary_design(self, requirement: Dict) -> Dict:
        """生成默认初步设计方案"""
        regions = requirement.get("功能区域", [])
        preliminary = {"初步设计方案": {}}
        
        region_standards = {
            "开放式办公区": {"illuminance": 300, "ugr": 19, "cri": 80, "cct": (3000, 5000), "lpd": 9},
            "会议室": {"illuminance": 300, "ugr": 19, "cri": 80, "cct": (3000, 4000), "lpd": 8},
            "接待区": {"illuminance": 300, "ugr": 19, "cri": 80, "cct": (3500, 4500), "lpd": 10},
            "总经理办公室": {"illuminance": 500, "ugr": 19, "cri": 80, "cct": (3000, 5000), "lpd": 9},
            "办公室": {"illuminance": 300, "ugr": 19, "cri": 80, "cct": (3000, 5000), "lpd": 9},
            "走廊": {"illuminance": 100, "ugr": 25, "cri": 70, "cct": (4000, 5000), "lpd": 3},
        }
        
        for region in regions:
            region_name = region.get("区域名称", "")
            area = region.get("面积", 20)
            
            if not region_name:
                continue
            
            std = region_standards.get(region_name, {"illuminance": 300, "ugr": 19, "cri": 80, "cct": (3000, 5000), "lpd": 9})
            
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
    
    def _generate_final_design_with_llm(
        self,
        requirement: Dict,
        preliminary_design: Dict,
        fixtures_by_region: Dict[str, List[Dict]]
    ) -> Dict:
        """使用LLM生成最终设计方案"""
        if not self.llm:
            self._output("大模型未加载，使用默认方案")
            return self._generate_default_final_design(requirement, preliminary_design, fixtures_by_region)
        
        user_requirement = json.dumps(requirement, ensure_ascii=False, indent=2)
        preliminary_str = json.dumps(preliminary_design, ensure_ascii=False, indent=2)
        
        fixtures_context = ""
        for region_name, fixtures in fixtures_by_region.items():
            fixtures_context += f"\n=== {region_name} 可用灯具 ===\n"
            for i, f in enumerate(fixtures, 1):
                params = f.get("灯具参数", {})
                fixtures_context += (
                    f"灯具{i}: {f.get('产品型号', '未知')}\n"
                    f"  功率: {params.get('额定光源功率(瓦)', 'N/A')}W\n"
                    f"  光通量: {params.get('总光通量(流明)', 'N/A')}lm\n"
                    f"  色温: {params.get('色温(K)', 'N/A')}K\n"
                    f"  显色指数: {params.get('显色指数(RA)', 'N/A')}\n"
                    f"  安装方式: {params.get('安装方式', 'N/A')}\n"
                    f"  可调性: {params.get('可调性', 'N/A')}\n"
                    f"  价格: ¥{params.get('单价(元)', 0)}\n"
                    f"  FILE_ID: {f.get('file_id', '')}\n\n"
                )
        
        system_prompt = """你是一个专业的灯光设计师，请根据初步设计方案和可用灯具，生成最终设计方案。

## 强制 JSON 结构（缺一不可） ##
{
    "最终设计方案": {
        "区域名称1": {
            "照度要求(lux)": 数字,
            "照明功率密度（LPD）W/m²": 数字,
            "照明功率密度（LPD）W/m²估算值": 数字,
            "平均照度（lux）估算值": 数字,
            "推荐灯具": [
                {
                    "产品型号": "型号",
                    "file_id": "从可用灯具中复制对应的FILE_ID",
                    "灯具参数": {
                        "光源种类": "LED",
                        "额定光源功率(瓦)": 数字,
                        "总光通量(流明)": 数字,
                        "色温(K)": 数字,
                        "显色指数(RA)": 数字,
                        "安装方式": "安装方式",
                        "可调性": "可调性",
                        "单价(元)": 数字
                    },
                    "灯具数量": 数字,
                    "单区域小计(元)": 数字
                }
            ],
            "预算（元）": 数字,
            "设计理念": "设计说明",
            "符合标准": "符合标准说明"
        },
        "项目总预算（元）": 数字
    }
}

## 设计原则 ##
1. 从可用灯具中选择最合适的灯具（推荐选择所有可用灯具）
2. 计算灯具数量：灯具数量 = 区域面积 × LPD / 单灯功率
3. 每个灯具的小计预算 = 灯具数量 × 单价
4. 区域总预算 = 所有推荐灯具的小计之和
5. 设计理念要简洁专业
6. 必须复制每个选中灯具的FILE_ID到file_id字段
7. 推荐灯具数组应包含所有可用灯具

请只返回JSON格式的结果，不要包含其他说明文字。"""

        prompt = f"""【用户需求】
{user_requirement}

【初步设计方案】
{preliminary_str}

【可用灯具】
{fixtures_context if fixtures_context else "暂无可用灯具"}

请根据以上信息生成最终设计方案（JSON格式）："""

        try:
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=prompt)
            ]
            response = self.llm.invoke(messages)
            result_text = response.content
            
            json_match = re.search(r'\{[\s\S]*"最终设计方案"[\s\S]*"项目总预算（元）"[\s\S]*\}', result_text)
            if json_match:
                return json.loads(json_match.group(0))
            else:
                return self._generate_default_final_design(requirement, preliminary_design, fixtures_by_region)
        except Exception as e:
            self._output(f"LLM生成最终设计方案失败: {str(e)}")
            return self._generate_default_final_design(requirement, preliminary_design, fixtures_by_region)
    
    def _generate_default_final_design(
        self,
        requirement: Dict,
        preliminary_design: Dict,
        fixtures_by_region: Dict[str, List[Dict]]
    ) -> Dict:
        """生成默认最终设计方案"""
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
            
            recommended_fixtures = []
            region_budget = 0
            
            for selected_fixture in fixtures:
                power = selected_fixture["灯具参数"].get("额定光源功率(瓦)") or 20
                price = selected_fixture["灯具参数"].get("单价(元)") or 300
                
                lpd = region_params.get("照明功率密度（LPD）W/m²", 9)
                total_power_needed = area * lpd
                fixture_count = max(1, int(total_power_needed / power)) if power and power > 0 else 1
                
                fixture_budget = fixture_count * price
                region_budget += fixture_budget
                
                recommended_fixtures.append({
                    "产品型号": selected_fixture.get("产品型号", ""),
                    "file_id": selected_fixture.get("file_id", ""),
                    "灯具参数": selected_fixture["灯具参数"],
                    "灯具数量": fixture_count,
                    "单区域小计(元)": round(fixture_budget, 2)
                })
            
            total_budget += region_budget
            
            final_design["最终设计方案"][region_name] = {
                "照度要求(lux)": region_params.get("照度要求(lux)", 300),
                "照明功率密度（LPD）W/m²": region_params.get("照明功率密度（LPD）W/m²", 9),
                "照明功率密度（LPD）W/m²估算值": region_params.get("照明功率密度（LPD）W/m²", 9),
                "平均照度（lux）估算值": region_params.get("照度要求(lux)", 300),
                "推荐灯具": recommended_fixtures,
                "预算（元）": round(region_budget, 2),
                "设计理念": f"选用多款LED灯具组合，满足{region_name}照明需求，兼顾节能与舒适。",
                "符合标准": f"符合GB 50034-2013《建筑照明设计标准》，照度{region_params.get('照度要求(lux)', 300)}lux，UGR≤{region_params.get('统一眩光值（UGR）', 19)}，LPD≤{region_params.get('照明功率密度（LPD）W/m²', 9)}W/m²"
            }
        
        final_design["最终设计方案"]["项目总预算（元）"] = round(total_budget, 2)
        
        return final_design
    
    def run_design_workflow(self, requirement: Dict, top_k: int = None) -> Generator[str, None, Dict]:
        """运行完整的设计流程"""
        output_lines = []
        
        def add_output(line: str):
            output_lines.append(line)
        
        self.set_output_callback(add_output)
        
        self.selected_fixtures = []
        self.design_standards = []
        
        self._output("===== 开始灯光设计方案生成 =====")
        self._output(f"用户需求: ")
        self._output(json.dumps(requirement, ensure_ascii=False, indent=2))
        self._output("")
        
        yield "\n".join(output_lines)
        
        if top_k is None:
            top_k = requirement.get("每区域推荐灯具数量", 1)
        
        self._output(f"【步骤1/4】检索相关设计标准...")
        qa_list = self._generate_questions_for_retrieval(requirement)
        self._output(f"生成 {len(qa_list)} 个检索问题")
        
        all_q_d = []
        for qa in qa_list:
            question = qa['问题']
            self._output(f"检索问题: {question}")
            self._output("正在检索相关文档（Top 5）...")
            
            docs = self.retrieve_design_standards(question, top_k=5)
            self.design_standards.extend(docs)
            all_q_d.append({"question": question, "docs": docs})
            
            for i, doc in enumerate(docs, 1):
                self._output(f"检索到文档 {i}: {doc['source']}")
            
            yield "\n".join(output_lines)
        
        design_context = ""
        self._output("\n使用大模型回答检索问题...")
        self._output("-" * 50)
        
        for qa in all_q_d:
            question = qa['question']
            docs = qa['docs']
            
            self._output(f"\n问题: {question}")
            
            if self.llm:
                answer = self._answer_question_with_llm(question, docs)
                self._output(f"回答: {answer}")
                design_context += f"问题: {question}\n回答: {answer}\n\n"
            else:
                self._output("大模型未加载，跳过问题回答")
            
            yield "\n".join(output_lines)
        
        self._output("\n【步骤2/4】生成初步设计方案...")
        self._output("-" * 50)
        
        if not design_context:
            design_context = "\n\n".join([d['content'] for d in self.design_standards[:10]])
        
        preliminary_design = self._generate_preliminary_design_with_llm(requirement, design_context)
        
        self._output(json.dumps(preliminary_design, ensure_ascii=False, indent=4))
        self._output("")
        self._output("-" * 50)
        self._output("【步骤2/4】初步设计方案生成完成")
        
        yield "\n".join(output_lines)
        
        self._output("\n【步骤3/4】检索匹配的灯具产品...")
        self._output("开始按区域进行结构化筛选...")
        self._output("")
        
        fixtures_by_region = {}
        total_fixtures = 0
        
        for region_name, region_data in preliminary_design.get("初步设计方案", {}).items():
            self._output(f"=== 筛选 {region_name} 区域 ===")
            
            params = region_data.get("灯具推荐参数范围", {})
            self._output(f"区域参数: {json.dumps(params, ensure_ascii=False)}")
            
            power_range = params.get("额定光源功率(瓦)", [15, 30])
            flux_range = params.get("总光通量(流明)", [1500, 3000])
            cct_range = params.get("色温(K)", [3000, 5000])
            cri_range = params.get("显色指数(RA)", [80, 100])
            
            filter_conditions = []
            if power_range:
                filter_conditions.append(f"功率: {power_range[0]}-{power_range[1]}W")
            if flux_range:
                filter_conditions.append(f"光通量: {flux_range[0]}-{flux_range[1]}lm")
            if cct_range:
                filter_conditions.append(f"色温: {cct_range[0]}-{cct_range[1]}K")
            if cri_range:
                filter_conditions.append(f"显指: {cri_range[0]}-{cri_range[1]}")
            
            self._output(f"筛选条件: {' + '.join(filter_conditions)}")
            self._output("")
            
            self._output("--- 结构化筛选开始 ---")
            filter_desc = f"{power_range[0]}-{power_range[1]}W & {flux_range[0]}-{flux_range[1]}lm & {cct_range[0]}-{cct_range[1]}K & CRI{cri_range[0]}-{cri_range[1]}" if all([power_range, flux_range, cct_range, cri_range]) else "自定义筛选"
            self._output(f"筛选参数: {{'min_power': {power_range[0] if power_range else 'None'}, 'max_power': {power_range[1] if power_range else 'None'}, 'min_flux': {flux_range[0] if flux_range else 'None'}, 'max_flux': {flux_range[1] if flux_range else 'None'}, 'min_cct': {cct_range[0] if cct_range else 'None'}, 'max_cct': {cct_range[1] if cct_range else 'None'}, 'min_cri': {cri_range[0] if cri_range else 'None'}, 'max_cri': {cri_range[1] if cri_range else 'None'}}}")
            
            result = self.search_fixtures_by_params(
                min_power=power_range[0] if power_range else None,
                max_power=power_range[1] if power_range else None,
                min_flux=flux_range[0] if flux_range else None,
                max_flux=flux_range[1] if flux_range else None,
                min_cct=cct_range[0] if cct_range else None,
                max_cct=cct_range[1] if cct_range else None,
                min_cri=cri_range[0] if cri_range else None,
                max_cri=cri_range[1] if cri_range else None,
                top_k=top_k
            )
            
            total_count = result.get("total_count", 0)
            sampled_count = result.get("sampled_count", 0)
            fixtures = result.get("fixtures", [])
            
            self._output(f"✅ 符合 {filter_desc} 的灯具总数：{total_count}")
            self._output(f"✅ 符合筛选的灯具总数：{total_count}，随机抽取：{sampled_count} 个")
            
            region_fixtures = []
            valid_fixtures = []
            for i, fixture in enumerate(fixtures[:top_k], 1):
                if not fixture.get('product_model'):
                    continue
                valid_fixtures.append(fixture)
                self._output(f"  灯具{i}: {fixture.get('product_model', '未知型号')}")
                self._output(f"    品牌: {fixture.get('brand', '未知')}")
                self._output(f"    功率: {fixture.get('power_w', 'N/A')}W")
                self._output(f"    光通量: {fixture.get('flux_lm', 'N/A')}lm")
                self._output(f"    色温: {fixture.get('cct_k', 'N/A')}K")
                self._output(f"    显色指数: {fixture.get('cri_ra', 'N/A')}")
                self._output(f"    安装方式: {fixture.get('installation_method', 'N/A')}")
                self._output(f"    可调性: {fixture.get('adjustability', 'N/A')}")
                price = fixture.get('price', 0)
                if price and price > 0:
                    self._output(f"    价格: ¥{price}")
                else:
                    self._output(f"    价格: 暂无")
                
                region_fixtures.append({
                    "产品型号": fixture.get('product_model', ''),
                    "灯具参数": {
                        "光源种类": "LED",
                        "额定光源功率(瓦)": fixture.get('power_w'),
                        "总光通量(流明)": fixture.get('flux_lm'),
                        "色温(K)": fixture.get('cct_k'),
                        "显色指数(RA)": fixture.get('cri_ra'),
                        "安装方式": fixture.get('installation_method', ''),
                        "可调性": fixture.get('adjustability', ''),
                        "单价(元)": price if price and price > 0 else None
                    },
                    "product_id": fixture.get('product_id'),
                    "file_id": fixture.get('file_id', ''),
                    "source_file": fixture.get('source_file', ''),
                    "suitable_region": region_name
                })
            
            self._output(f"--- 返回字段完整的 {len(valid_fixtures)} 个灯具 ---")
            
            fixtures_by_region[region_name] = region_fixtures
            self.selected_fixtures.extend(region_fixtures)
            total_fixtures += len(region_fixtures)
            self._output("")
            
            yield "\n".join(output_lines)
        
        self._output(f"=== 所有结构化筛选出的灯具 ===")
        self._output(f"总共通过结构化筛选找到 {total_fixtures} 个灯具产品")
        self._output("")
        
        yield "\n".join(output_lines)
        
        self._output("【步骤4/4】生成最终设计方案（含预算分析）...")
        self._output("-" * 50)
        
        final_design = self._generate_final_design_with_llm(requirement, preliminary_design, fixtures_by_region)
        
        self._output(json.dumps(final_design, ensure_ascii=False, indent=4))
        self._output("")
        self._output("-" * 50)
        self._output("【步骤4/4】最终设计方案生成完成")
        self._output("")
        
        self._output("【步骤5/5】生成设计方案表格...")
        table_path = self.generate_design_table(final_design)
        if table_path:
            self._output(f"表格已生成: {table_path}")
            table_filename = os.path.basename(table_path)
            self._output(f"TABLE_IMAGE_URL:/api/v1/lighting-intelligent/table/download/{table_filename}")
        self._output("")
        yield "\n".join(output_lines)
        
        self._output("【步骤6/6】自动保存到审核系统...")
        try:
            from backend.app.api.v1.audit import create_scheme_auto
        except ImportError:
            from app.api.v1.audit import create_scheme_auto
        
        scheme_id = create_scheme_auto(final_design, requirement)
        if scheme_id:
            self._output(f"方案已自动保存到审核系统，ID: {scheme_id}")
        else:
            self._output("方案保存到审核系统失败")
        self._output("")
        
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        
        final_design_with_images = self._add_image_urls_to_final_design(final_design)
        
        result_data = {
            "timestamp": timestamp,
            "requirement": requirement,
            "preliminary_design": preliminary_design,
            "fixtures_by_region": fixtures_by_region,
            "final_design": final_design_with_images,
            "total_budget": final_design.get("最终设计方案", {}).get("项目总预算（元）", 0)
        }
        
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        results_dir = os.path.join(base_dir, "design_results")
        os.makedirs(results_dir, exist_ok=True)
        
        result_file = os.path.join(results_dir, f"{timestamp}_design_result.json")
        try:
            with open(result_file, 'w', encoding='utf-8') as f:
                json.dump(result_data, f, ensure_ascii=False, indent=2)
            self._output(f"设计结果已保存至: {result_file}")
        except Exception as e:
            self._output(f"保存设计结果失败: {str(e)}")
        
        self._output("")
        
        yield "\n".join(output_lines)
        
        return {
            "output_log": "\n".join(output_lines),
            "preliminary_design": preliminary_design,
            "fixtures_by_region": fixtures_by_region,
            "final_design": final_design,
            "total_budget": final_design.get("最终设计方案", {}).get("项目总预算（元）", 0)
        }
    
    def run_design_workflow_sync(self, requirement: Dict, top_k: int = None) -> Dict:
        """同步运行设计流程"""
        if top_k is None:
            top_k = requirement.get("每区域推荐灯具数量", 1)
        
        output_log = ""
        preliminary_design = {}
        fixtures_by_region = {}
        final_design = {}
        
        for output in self.run_design_workflow(requirement, top_k):
            output_log = output
        
        try:
            prelim_match = re.search(r'"初步设计方案"[\s\S]*?(?=\n【步骤2/4】初步设计方案生成完成)', output_log)
            if prelim_match:
                prelim_json = "{" + prelim_match.group(0)
                preliminary_design = json.loads(prelim_json.rstrip())
        except:
            pass
        
        try:
            final_match = re.search(r'"最终设计方案"[\s\S]*?"项目总预算（元）":\s*[\d.]+[\s\S]*?\}', output_log)
            if final_match:
                final_json = "{" + final_match.group(0)
                final_design = json.loads(final_json)
        except:
            pass
        
        if final_design and "最终设计方案" in final_design:
            for region_name, region_data in final_design["最终设计方案"].items():
                if region_name == "项目总预算（元）":
                    continue
                if "推荐灯具" in region_data:
                    fixtures_by_region[region_name] = region_data["推荐灯具"]
        
        total_budget = final_design.get("最终设计方案", {}).get("项目总预算（元）", 0)
        
        return {
            "output_log": output_log,
            "preliminary_design": preliminary_design,
            "fixtures_by_region": fixtures_by_region,
            "final_design": final_design,
            "total_budget": total_budget
        }
    
    def generate_design_table(self, final_design: Dict, output_path: str = None) -> Optional[str]:
        """生成最终设计方案表格图片（按照notebook中的实现）"""
        try:
            from PIL import Image, ImageDraw, ImageFont
            PIL_AVAILABLE = True
        except ImportError:
            self._output("警告: Pillow未安装，无法生成表格")
            return None
        
        if not final_design or "最终设计方案" not in final_design:
            self._output("警告: 没有最终设计方案数据")
            return None
        
        fixtures_data = self._extract_fixtures_from_final_design(final_design)
        
        if not fixtures_data:
            self._output("警告: 没有找到灯具数据")
            return None
        
        if output_path is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
            output_dir = os.path.join(base_dir, "design_results")
            os.makedirs(output_dir, exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = os.path.join(output_dir, f"{timestamp}_design_table.png")
        
        table_img = self._draw_final_design_table(fixtures_data)
        
        if table_img:
            table_img.save(output_path, dpi=(300, 300))
            self._output(f"表格已保存至: {output_path}")
            return output_path
        
        return None
    
    def _extract_fixtures_from_final_design(self, final_design: Dict) -> List[Dict]:
        """从最终设计方案中提取灯具信息"""
        fixtures = []
        
        design_scheme = final_design.get("最终设计方案", {})
        if not isinstance(design_scheme, dict):
            return fixtures
        
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        image_base_dir = os.path.join(base_dir, "灯具图片和配光曲线图")
        
        for area_name, area_data in design_scheme.items():
            if area_name == "项目总预算（元）":
                continue
            
            if isinstance(area_data, dict) and "推荐灯具" in area_data:
                fixture_data = area_data["推荐灯具"]
                
                if isinstance(fixture_data, list):
                    for fixture in fixture_data:
                        if isinstance(fixture, dict) and "产品型号" in fixture:
                            params = fixture.get("灯具参数", {})
                            file_id = fixture.get("file_id", "") or params.get("file_id", "")
                            
                            product_img_path = ""
                            curve_img_path = ""
                            
                            if file_id:
                                product_dir = os.path.join(image_base_dir, file_id)
                                if os.path.exists(product_dir):
                                    product_img_path = os.path.join(product_dir, f"{file_id}灯具图片.jpg")
                                    curve_img_path = os.path.join(product_dir, f"{file_id}配光曲线图.jpg")
                                    
                                    if not os.path.exists(product_img_path):
                                        product_img_path = ""
                                    if not os.path.exists(curve_img_path):
                                        curve_img_path = ""
                            
                            fixtures.append({
                                "product_model": fixture["产品型号"],
                                "area": area_name,
                                "quantity": fixture.get("灯具数量", 1),
                                "price": params.get("单价(元)", 0),
                                "rated_power_w": params.get("额定光源功率(瓦)", "N/A"),
                                "total_lum_lm": params.get("总光通量(流明)", "N/A"),
                                "cct_k": params.get("色温(K)", "N/A"),
                                "product_img_path": product_img_path,
                                "curve_img_path": curve_img_path,
                                "design_concept": area_data.get("设计理念", "")
                            })
        
        return fixtures

    def _add_image_urls_to_final_design(self, final_design: Dict) -> Dict:
        """为最终设计方案中的每个灯具添加图片URL"""
        import copy
        result = copy.deepcopy(final_design)
        
        design_scheme = result.get("最终设计方案", {})
        if not isinstance(design_scheme, dict):
            return result
        
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        image_base_dir = os.path.join(base_dir, "灯具图片和配光曲线图")
        
        for area_name, area_data in design_scheme.items():
            if area_name == "项目总预算（元）":
                continue
            
            if isinstance(area_data, dict) and "推荐灯具" in area_data:
                fixtures = area_data["推荐灯具"]
                
                if isinstance(fixtures, list):
                    for fixture in fixtures:
                        if isinstance(fixture, dict):
                            file_id = fixture.get("file_id", "")
                            
                            if file_id:
                                product_img_path = os.path.join(image_base_dir, file_id, f"{file_id}灯具图片.jpg")
                                
                                if os.path.exists(product_img_path):
                                    fixture["image_url"] = f"/luminaire-images/-{file_id}/-{file_id}灯具图片.jpg"
        
        return result
    
    def _draw_final_design_table(self, search_results: List[Dict], dpi: int = 300) -> Optional[Any]:
        """绘制最终设计方案表格（按照notebook实现）"""
        try:
            from PIL import Image, ImageDraw, ImageFont
        except ImportError:
            return None
        
        if not search_results:
            return None
        
        cols = 9
        rows = len(search_results) + 1
        cell_width = [200, 200, 120, 120, 120, 120, 120, 120, 200]
        cell_height = 180
        margin = 40
        line_width = 1
        
        scale_factor = dpi / 96
        total_width = int(sum(cell_width) * scale_factor) + margin * 2
        total_height = int(cell_height * rows * scale_factor) + margin * 2 + int(50 * scale_factor)
        cell_width_scaled = [int(w * scale_factor) for w in cell_width]
        cell_height_scaled = int(cell_height * scale_factor)
        margin_scaled = int(margin * scale_factor)
        
        table_img = Image.new('RGB', (total_width, total_height), color='white')
        draw = ImageDraw.Draw(table_img)
        
        header_font = self._get_font(int(14 * scale_factor))
        content_font = self._get_font(int(12 * scale_factor))
        title_font = self._get_font(int(20 * scale_factor))
        
        title = "最终设计方案 - 灯具推荐清单"
        title_bbox = draw.textbbox((0, 0), title, font=title_font)
        title_x = (total_width - (title_bbox[2] - title_bbox[0])) // 2
        draw.text((title_x, margin_scaled // 2), title, font=title_font, fill='black')
        
        headers = ["灯具图片", "灯具型号", "区域", "数量", "单价(元)", "功率(W)", "光通量(lm)", "色温(K)", "配光曲线"]
        y = margin_scaled + (title_bbox[3] - title_bbox[1]) + 10 * scale_factor
        
        for col in range(cols):
            x = margin_scaled + sum(cell_width_scaled[:col])
            draw.rectangle(
                [x, y, x + cell_width_scaled[col], y + cell_height_scaled],
                fill='#e6f2ff', outline='#80b3ff', width=line_width
            )
            text = headers[col]
            text_bbox = draw.textbbox((0, 0), text, font=header_font)
            text_x = x + (cell_width_scaled[col] - (text_bbox[2] - text_bbox[0])) // 2
            text_y = y + (cell_height_scaled - (text_bbox[3] - text_bbox[1])) // 2
            draw.text((text_x, text_y), text, font=header_font, fill='black')
        
        for row_idx, result in enumerate(search_results):
            y = margin_scaled + (title_bbox[3] - title_bbox[1]) + 10 * scale_factor + cell_height_scaled + line_width + row_idx * (cell_height_scaled + line_width)
            bg_color = 'white' if row_idx % 2 == 0 else '#f9f9f9'
            
            for col in range(cols):
                x = margin_scaled + sum(cell_width_scaled[:col])
                draw.rectangle(
                    [x, y, x + cell_width_scaled[col], y + cell_height_scaled],
                    fill=bg_color, outline='#cccccc', width=line_width
                )
                
                if col == 0:
                    img_path = result.get("product_img_path", "")
                    if img_path and os.path.exists(img_path):
                        try:
                            with Image.open(img_path) as img:
                                if img.mode in ('RGBA', 'LA'):
                                    background = Image.new(img.mode[:-1], img.size, (255, 255, 255))
                                    background.paste(img, img.split()[-1])
                                    img = background
                                
                                padding = 10 * scale_factor
                                max_width = cell_width_scaled[col] - 2 * padding
                                max_height = cell_height_scaled - 2 * padding
                                img_ratio = min(max_width / img.width, max_height / img.height)
                                new_width = int(img.width * img_ratio)
                                new_height = int(img.height * img_ratio)
                                img_resized = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                                img_x = x + padding + (max_width - new_width) // 2
                                img_y = y + padding + (max_height - new_height) // 2
                                table_img.paste(img_resized, (int(img_x), int(img_y)))
                        except Exception as e:
                            draw.text((x + 10 * scale_factor, y + cell_height_scaled // 2), "图片错误", font=content_font, fill='red')
                    else:
                        draw.text((x + 10 * scale_factor, y + cell_height_scaled // 2), "无图片", font=content_font, fill='gray')
                
                elif col == 1:
                    model = result.get("product_model", "未知型号")
                    text_bbox = draw.textbbox((0, 0), model, font=content_font)
                    text_x = x + (cell_width_scaled[col] - (text_bbox[2] - text_bbox[0])) // 2
                    text_y = y + (cell_height_scaled - (text_bbox[3] - text_bbox[1])) // 2
                    draw.text((text_x, text_y), model, font=content_font, fill='black')
                
                elif col == 2:
                    area = str(result.get("area", "未知区域"))
                    text_bbox = draw.textbbox((0, 0), area, font=content_font)
                    text_x = x + (cell_width_scaled[col] - (text_bbox[2] - text_bbox[0])) // 2
                    text_y = y + (cell_height_scaled - (text_bbox[3] - text_bbox[1])) // 2
                    draw.text((text_x, text_y), area, font=content_font, fill='black')
                
                elif col == 3:
                    qty = str(result.get("quantity", 1))
                    text_bbox = draw.textbbox((0, 0), qty, font=content_font)
                    text_x = x + (cell_width_scaled[col] - (text_bbox[2] - text_bbox[0])) // 2
                    text_y = y + (cell_height_scaled - (text_bbox[3] - text_bbox[1])) // 2
                    draw.text((text_x, text_y), qty, font=content_font, fill='black')
                
                elif col == 4:
                    price = result.get("price", 0)
                    text = f"{price:.2f}" if isinstance(price, (int, float)) else str(price)
                    text_bbox = draw.textbbox((0, 0), text, font=content_font)
                    text_x = x + (cell_width_scaled[col] - (text_bbox[2] - text_bbox[0])) // 2
                    text_y = y + (cell_height_scaled - (text_bbox[3] - text_bbox[1])) // 2
                    draw.text((text_x, text_y), text, font=content_font, fill='black')
                
                elif col == 5:
                    power = str(result.get("rated_power_w", "N/A"))
                    if 'W' in power:
                        power = power.replace('W', '').strip()
                    text_bbox = draw.textbbox((0, 0), power, font=content_font)
                    text_x = x + (cell_width_scaled[col] - (text_bbox[2] - text_bbox[0])) // 2
                    text_y = y + (cell_height_scaled - (text_bbox[3] - text_bbox[1])) // 2
                    draw.text((text_x, text_y), power, font=content_font, fill='black')
                
                elif col == 6:
                    flux = str(result.get("total_lum_lm", "N/A"))
                    if 'lm' in flux:
                        flux = flux.replace('lm', '').strip()
                    text_bbox = draw.textbbox((0, 0), flux, font=content_font)
                    text_x = x + (cell_width_scaled[col] - (text_bbox[2] - text_bbox[0])) // 2
                    text_y = y + (cell_height_scaled - (text_bbox[3] - text_bbox[1])) // 2
                    draw.text((text_x, text_y), flux, font=content_font, fill='black')
                
                elif col == 7:
                    cct = str(result.get("cct_k", "N/A"))
                    if 'K' in cct:
                        cct = cct.replace('K', '').strip()
                    text_bbox = draw.textbbox((0, 0), cct, font=content_font)
                    text_x = x + (cell_width_scaled[col] - (text_bbox[2] - text_bbox[0])) // 2
                    text_y = y + (cell_height_scaled - (text_bbox[3] - text_bbox[1])) // 2
                    draw.text((text_x, text_y), cct, font=content_font, fill='black')
                
                elif col == 8:
                    curve_path = result.get("curve_img_path", "")
                    if curve_path and os.path.exists(curve_path):
                        try:
                            with Image.open(curve_path) as img:
                                padding = 10 * scale_factor
                                max_width = cell_width_scaled[col] - 2 * padding
                                max_height = cell_height_scaled - 2 * padding
                                img_ratio = min(max_width / img.width, max_height / img.height)
                                new_size = (int(img.width * img_ratio), int(img.height * img_ratio))
                                img_resized = img.resize(new_size, Image.Resampling.LANCZOS)
                                img_x = x + padding + (max_width - new_size[0]) // 2
                                img_y = y + padding + (max_height - new_size[1]) // 2
                                table_img.paste(img_resized, (int(img_x), int(img_y)))
                        except Exception as e:
                            draw.text((x + 10 * scale_factor, y + cell_height_scaled // 2), "曲线加载失败", font=content_font, fill='red')
                    else:
                        draw.text((x + 10 * scale_factor, y + cell_height_scaled // 2), "无曲线", font=content_font, fill='gray')
        
        return table_img
    
    def _get_font(self, size: int = 12):
        """获取支持中文的字体"""
        try:
            from PIL import ImageFont
        except ImportError:
            return None
        
        font_paths = [
            "C:/Windows/Fonts/simhei.ttf",
            "C:/Windows/Fonts/simsun.ttc",
            "C:/Windows/Fonts/msyh.ttc",
            "/System/Library/Fonts/PingFang.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
        ]
        
        for path in font_paths:
            if os.path.exists(path):
                try:
                    return ImageFont.truetype(path, size)
                except:
                    pass
        
        try:
            return ImageFont.load_default()
        except:
            return None


lighting_intelligent_service = None


def get_lighting_intelligent_service(force_reload: bool = False) -> LightingIntelligentService:
    """获取灯具智能推荐服务实例"""
    global lighting_intelligent_service
    if lighting_intelligent_service is None or force_reload:
        if force_reload:
            LightingIntelligentService.reset_instance()
        lighting_intelligent_service = LightingIntelligentService()
    return lighting_intelligent_service
