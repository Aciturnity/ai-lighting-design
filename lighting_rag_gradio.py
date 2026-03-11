# -*- coding: utf-8 -*-
import os
import torch
import re
import json
import warnings
from typing import List, Dict, Any
from datetime import datetime

warnings.filterwarnings('ignore')

os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.schema import Document
from langchain_community.document_loaders import UnstructuredMarkdownLoader
from langchain_community.retrievers import BM25Retriever

try:
    from langchain.embeddings import HuggingFaceBgeEmbeddings
except ImportError:
    from langchain_community.embeddings import HuggingFaceBgeEmbeddings

import faiss
import numpy as np
import gradio as gr


class SimpleLightingDesignRAG:
    def __init__(
        self,
        design_docs_dir: str,
        embedding_model: str = "./bge-m3",
        api_key: str = 'empty',
        base_url: str = 'http://192.168.124.9:1234/v1',
        model_name: str = "qwen/qwen3-30b-a3b-2507"
    ):
        self.design_docs_dir = design_docs_dir
        self.embedding_model_path = embedding_model
        self.api_key = api_key
        self.base_url = base_url
        self.model_name = model_name
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        
        self.documents = []
        self.embeddings = None
        self.index = None
        self.doc_metadata = []
        self.llm = None
        
        self._init_embeddings()
        self._load_documents()
        self._create_faiss_index()
        self._init_llm()
        
        print("简化版灯光设计RAG系统准备就绪")
    
    def _init_embeddings(self):
        print(f"加载嵌入模型: {self.embedding_model_path}")
        
        if not os.path.exists(self.embedding_model_path):
            print(f"模型目录 {self.embedding_model_path} 不存在，正在下载...")
            self._download_model()
        
        try:
            self.embeddings = HuggingFaceBgeEmbeddings(
                model_name=self.embedding_model_path,
                model_kwargs={'device': self.device},
                encode_kwargs={'normalize_embeddings': True}
            )
            print("嵌入模型加载成功")
        except Exception as e:
            raise RuntimeError(f"嵌入模型加载失败: {str(e)}")
    
    def _download_model(self):
        from huggingface_hub import snapshot_download
        print("开始下载 bge-m3 模型...")
        snapshot_download(
            repo_id='BAAI/bge-m3',
            local_dir=self.embedding_model_path,
            local_dir_use_symlinks=False
        )
        print("bge-m3 模型下载完成！")
    
    def _load_documents(self):
        print(f"加载设计标准文档: {self.design_docs_dir}")
        
        if not os.path.exists(self.design_docs_dir):
            raise FileNotFoundError(f"文档目录不存在: {self.design_docs_dir}")
        
        all_docs = []
        for filename in os.listdir(self.design_docs_dir):
            if filename.lower().endswith(('.md', '.markdown')):
                file_path = os.path.join(self.design_docs_dir, filename)
                try:
                    loader = UnstructuredMarkdownLoader(file_path, mode='single', strategy='by_paged')
                    docs = loader.load()
                    for doc in docs:
                        doc.metadata['source'] = filename
                    all_docs.extend(docs)
                    print(f"已加载: {filename}")
                except Exception as e:
                    print(f"加载 {filename} 失败: {str(e)}")
        
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=50,
            length_function=len
        )
        
        self.documents = text_splitter.split_documents(all_docs)
        print(f"文档加载完成: {len(self.documents)} 个片段")
    
    def _create_faiss_index(self):
        print("创建FAISS向量索引...")
        
        texts = [doc.page_content for doc in self.documents]
        self.doc_metadata = [doc.metadata for doc in self.documents]
        
        embedding_vectors = self.embeddings.embed_documents(texts)
        embedding_vectors = np.array(embedding_vectors, dtype=np.float32)
        
        dimension = embedding_vectors.shape[1]
        self.index = faiss.IndexFlatL2(dimension)
        self.index.add(embedding_vectors)
        
        print(f"FAISS索引创建完成，共 {self.index.ntotal} 个向量")
    
    def _init_llm(self):
        try:
            from langchain_openai import ChatOpenAI
            self.llm = ChatOpenAI(
                model=self.model_name,
                base_url=self.base_url,
                api_key=self.api_key
            )
            print(f"大模型加载完成: {self.model_name}")
        except Exception as e:
            print(f"大模型加载失败: {str(e)}")
            self.llm = None
    
    def retrieve(self, query: str, top_k: int = 5) -> List[Dict]:
        query_embedding = self.embeddings.embed_query(query)
        query_embedding = np.array([query_embedding], dtype=np.float32)
        
        distances, indices = self.index.search(query_embedding, top_k * 4)
        
        candidates = []
        for i, idx in enumerate(indices[0]):
            if idx < len(self.documents):
                doc = self.documents[idx]
                candidates.append({
                    "content": doc.page_content,
                    "source": doc.metadata.get("source", "未知文档"),
                    "distance": distances[0][i]
                })
        
        try:
            retriever = BM25Retriever.from_documents(
                [Document(page_content=c["content"], metadata={"source": c["source"]}) for c in candidates],
                k=top_k
            )
            bm25_docs = retriever.get_relevant_documents(query)
            results = []
            for doc in bm25_docs:
                results.append({
                    "content": doc.page_content,
                    "source": doc.metadata.get("source", "未知文档"),
                    "location": "文档片段"
                })
        except Exception as e:
            results = candidates[:top_k]
        
        return results
    
    def search_fixtures(self, query: str, top_k: int = 5) -> List[Dict]:
        fixture_keywords = ["灯具", "灯", "LED", "照明器", "投光灯", "路灯", "筒灯", "射灯", "面板灯", "灯管", "灯泡", "吸顶灯", "吊灯", "壁灯", "应急灯"]
        
        results = self.retrieve(query, top_k * 2)
        
        fixture_results = []
        for r in results:
            content = r["content"]
            if any(kw in content for kw in fixture_keywords):
                fixture_results.append(r)
        
        if not fixture_results:
            fixture_results = results
        
        return fixture_results[:top_k]
    
    def search_standards(self, query: str, top_k: int = 5) -> List[Dict]:
        standard_keywords = ["标准", "规范", "要求", "照度", "亮度", "功率", "色温", "显色指数", "眩光", "UGR", "LPD"]
        
        results = self.retrieve(query, top_k * 2)
        
        standard_results = []
        for r in results:
            content = r["content"]
            if any(kw in content for kw in standard_keywords):
                standard_results.append(r)
        
        if not standard_results:
            standard_results = results
        
        return standard_results[:top_k]


def create_gradio_app(rag_system: SimpleLightingDesignRAG):
    def search_documents(query, search_type, top_k):
        if not query.strip():
            return "请输入查询内容"
        
        try:
            if search_type == "灯具检索":
                results = rag_system.search_fixtures(query, int(top_k))
            elif search_type == "标准检索":
                results = rag_system.search_standards(query, int(top_k))
            else:
                results = rag_system.retrieve(query, int(top_k))
            
            output = ""
            for i, r in enumerate(results, 1):
                output += f"### 结果 {i}\n"
                output += f"**来源**: {r['source']}\n\n"
                output += f"**内容**:\n```\n{r['content'][:500]}...\n```\n\n"
                output += "---\n\n"
            
            return output if output else "未找到相关结果"
        except Exception as e:
            return f"检索出错: {str(e)}"
    
    with gr.Blocks(title="灯光设计标准检索系统") as app:
        gr.Markdown("# 灯光设计标准检索系统")
        gr.Markdown("基于BGE-M3嵌入模型和FAISS向量检索的灯光设计标准文档检索系统")
        
        with gr.Row():
            with gr.Column(scale=3):
                query_input = gr.Textbox(
                    label="查询内容",
                    placeholder="请输入您要检索的内容，如：灯具安装要求、照度标准、色温范围等",
                    lines=3
                )
            with gr.Column(scale=1):
                search_type = gr.Radio(
                    choices=["通用检索", "灯具检索", "标准检索"],
                    value="通用检索",
                    label="检索类型"
                )
                top_k = gr.Slider(
                    minimum=1,
                    maximum=20,
                    value=5,
                    step=1,
                    label="返回结果数量"
                )
        
        search_btn = gr.Button("检索", variant="primary")
        
        results_output = gr.Markdown(label="检索结果")
        
        search_btn.click(
            fn=search_documents,
            inputs=[query_input, search_type, top_k],
            outputs=results_output
        )
        
        gr.Markdown("""
        ### 使用说明
        - **通用检索**: 在所有文档中进行语义检索
        - **灯具检索**: 优先检索灯具相关内容
        - **标准检索**: 优先检索标准和规范相关内容
        
        ### 示例查询
        - "办公区照度标准是多少"
        - "LED灯具安装要求"
        - "道路照明眩光控制"
        - "博物馆照明显色指数要求"
        """)
    
    return app


if __name__ == "__main__":
    DESIGN_DOCS_DIR = "./规范标准md"
    
    rag = SimpleLightingDesignRAG(
        design_docs_dir=DESIGN_DOCS_DIR,
        embedding_model="./bge-m3"
    )
    
    app = create_gradio_app(rag)
    app.launch(server_name="0.0.0.0", server_port=7860, share=False)
