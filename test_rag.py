# -*- coding: utf-8 -*-
import os
import sys

os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'

def test_basic_functionality():
    print("=" * 50)
    print("灯光设计标准检索系统 - 基础测试")
    print("=" * 50)
    
    design_docs_dir = "./规范标准md"
    
    if not os.path.exists(design_docs_dir):
        print(f"错误: 文档目录不存在: {design_docs_dir}")
        return False
    
    print(f"\n1. 检查文档目录: {design_docs_dir}")
    files = [f for f in os.listdir(design_docs_dir) if f.endswith('.md')]
    print(f"   找到 {len(files)} 个Markdown文件")
    for f in files[:5]:
        print(f"   - {f}")
    if len(files) > 5:
        print(f"   ... 还有 {len(files) - 5} 个文件")
    
    print("\n2. 检查Python依赖...")
    required_packages = [
        'torch', 'faiss', 'numpy', 'langchain', 
        'langchain_community', 'gradio', 'huggingface_hub'
    ]
    missing_packages = []
    for pkg in required_packages:
        try:
            __import__(pkg)
            print(f"   ✓ {pkg}")
        except ImportError:
            print(f"   ✗ {pkg} (缺失)")
            missing_packages.append(pkg)
    
    if missing_packages:
        print(f"\n请安装缺失的依赖: pip install {' '.join(missing_packages)}")
        return False
    
    print("\n3. 检查/下载嵌入模型...")
    model_path = "./bge-m3"
    if os.path.exists(model_path):
        print(f"   模型目录已存在: {model_path}")
        files = os.listdir(model_path)
        print(f"   模型文件: {len(files)} 个")
    else:
        print(f"   模型目录不存在，将在首次运行时自动下载")
    
    return True


def run_simple_test():
    print("\n" + "=" * 50)
    print("运行简单检索测试")
    print("=" * 50)
    
    try:
        from simple_lighting_rag import SimpleLightingDesignRAG
        
        rag = SimpleLightingDesignRAG(
            design_docs_dir="./规范标准md",
            embedding_model="./bge-m3"
        )
        
        test_queries = [
            "办公区照度标准",
            "LED灯具安装要求",
            "道路照明眩光控制"
        ]
        
        for query in test_queries:
            print(f"\n查询: {query}")
            print("-" * 30)
            results = rag.retrieve(query, top_k=3)
            for i, r in enumerate(results, 1):
                print(f"{i}. 来源: {r['source']}")
                print(f"   内容: {r['content'][:100]}...")
        
        return True
    except Exception as e:
        print(f"测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    if test_basic_functionality():
        print("\n基础测试通过！")
        
        user_input = input("\n是否运行完整检索测试？(y/n): ")
        if user_input.lower() == 'y':
            run_simple_test()
    else:
        print("\n基础测试失败，请检查环境和依赖")
