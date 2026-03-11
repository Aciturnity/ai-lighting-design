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
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

try:
    from langchain.embeddings import HuggingFaceBgeEmbeddings
except ImportError:
    from langchain_community.embeddings import HuggingFaceBgeEmbeddings

import faiss
import numpy as np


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
        print(f"检索查询: {query}")
        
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
            print(f"BM25重排序失败: {e}")
            results = candidates[:top_k]
        
        print(f"检索到 {len(results)} 个相关文档")
        return results
    
    def search_fixtures(self, query: str, top_k: int = 5) -> List[Dict]:
        fixture_keywords = ["灯具", "灯", "LED", "照明器", "投光灯", "路灯", "筒灯", "射灯", "面板灯", "灯管", "灯泡"]
        
        results = self.retrieve(query, top_k)
        
        fixture_results = []
        for r in results:
            content = r["content"]
            if any(kw in content for kw in fixture_keywords):
                fixture_results.append(r)
        
        if not fixture_results:
            fixture_results = results
        
        return fixture_results[:top_k]
    
    def query(self, question: str, top_k: int = 5, max_tokens: int = 2048) -> Dict:
        docs = self.retrieve(question, top_k)
        
        context = "\n\n".join([
            f"【参考文档{i+1}】（来源：{doc['source']}）\n内容：{doc['content']}"
            for i, doc in enumerate(docs)
        ])
        
        if self.llm:
            system_prompt = """你是专业的灯光设计顾问，需基于参考文档回答用户问题。

### 规则 ###
1. 优先参考文档内容，不编造信息
2. 回答准确、专业，符合行业规范
3. 尽量简短回答
4. 若文档信息不足，需明确说明
5. 内容简洁，避免冗长"""
            
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=f"【用户问题】\n{question}\n\n【参考文档】\n{context}")
            ]
            
            try:
                response = self.llm.invoke(messages)
                answer = response.content
            except Exception as e:
                answer = f"大模型调用失败: {str(e)}\n\n参考文档内容:\n{context}"
        else:
            answer = f"大模型未加载，以下是检索到的相关内容:\n\n{context}"
        
        return {
            "question": question,
            "answer": answer,
            "sources": [{"source": doc["source"], "location": doc.get("location", "未知")} for doc in docs],
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
    
    def interactive_query(self):
        print("\n=== 灯光设计RAG系统 - 交互式查询模式（输入'exit'退出）===")
        while True:
            user_query = input("\n请输入您的问题：")
            if user_query.lower().strip() == "exit":
                print("退出查询模式")
                break
            if not user_query.strip():
                print("请输入有效的问题")
                continue
            try:
                result = self.query(user_query)
                print("\n" + "="*50)
                print("回答：")
                print(result["answer"])
                print("\n参考来源：")
                for i, source in enumerate(result["sources"], 1):
                    print(f"{i}. 文档：{source['source']}（{source['location']}）")
                print("="*50)
            except Exception as e:
                print(f"查询出错：{str(e)}")


if __name__ == "__main__":
    DESIGN_DOCS_DIR = "./规范标准md"
    
    rag = SimpleLightingDesignRAG(
        design_docs_dir=DESIGN_DOCS_DIR,
        embedding_model="./bge-m3"
    )
    
    rag.interactive_query()
