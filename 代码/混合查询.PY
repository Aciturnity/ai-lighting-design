import os
import json
import cv2
from pymilvus import connections, Collection, utility
import matplotlib.pyplot as plt
from PIL import Image
import numpy as np
import pandas as pd
import torch
import re

# 初始化 Milvus 连接
def init_milvus_connection():
    """初始化 Milvus 连接"""
    try:
        connections.connect("default", host="localhost", port="19530")
        print("Milvus 连接成功")
        return True
    except Exception as e:
        print(f"Milvus 连接失败: {e}")
        return False

# 初始化嵌入模型
def init_embeddings():
    """初始化嵌入模型"""
    try:
        from langchain_community.embeddings import HuggingFaceBgeEmbeddings
        device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"初始化嵌入模型，设备: {device}")
        
        # 使用本地模型路径或在线模型
        local_model_path = r"C:\Users\MyPC\Downloads\BAAIbge-m3"
        if os.path.exists(local_model_path):
            embeddings = HuggingFaceBgeEmbeddings(
                model_name=local_model_path,
                model_kwargs={'device': device},
                encode_kwargs={'normalize_embeddings': True, 'batch_size': 32},
            )
        else:
            # 备用在线模型
            embeddings = HuggingFaceBgeEmbeddings(
                model_name="BAAI/bge-m3",
                model_kwargs={'device': device},
                encode_kwargs={'normalize_embeddings': True},
            )
        
        print("嵌入模型加载成功！")
        return embeddings
    except Exception as e:
        print(f"嵌入模型加载失败: {e}")
        return None

def generate_query_vector(query_text, embeddings):
    """为查询文本生成向量"""
    try:
        if embeddings:
            vector = embeddings.embed_documents([query_text])[0]
            print(f"查询向量生成成功，维度: {len(vector)}")
            return vector
        else:
            print("使用随机向量（嵌入模型不可用）")
            return np.random.rand(1024).tolist()
    except Exception as e:
        print(f"向量生成失败: {e}")
        return np.random.rand(1024).tolist()

# ---------------------- 图像分类核心函数 ----------------------
def is_light_distribution_image(image_path, threshold=0.25):
    """通过边缘密度判断是否为配光图"""
    try:
        img = cv2.imread(image_path)
        if img is None:
            return False
        
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        edge_ratio = np.sum(edges > 0) / gray.size
        
        return edge_ratio > threshold
        
    except Exception as e:
        print(f"图像分析失败 {os.path.basename(image_path)}: {e}")
        return False

# ---------------------- 图片查找函数 ----------------------
def find_product_images(source_file_id, base_path=r"D:\Backup\桌面\lamp_products_md"):
    """
    根据 source_file_id 查找产品的图片和配光曲线图
    """
    # 1. 拼接正确的产品文件夹路径
    product_folder = os.path.join(base_path, source_file_id)
    if not os.path.exists(product_folder):
        print(f"警告: 产品文件夹不存在: {product_folder}")
        return {"product_image": None, "distribution_chart": None}
    
    # 2. 拼接图片目录
    images_path = os.path.join(product_folder, "auto", "images")
    if not os.path.exists(images_path):
        print(f"警告: 图片文件夹不存在: {images_path}")
        return {"product_image": None, "distribution_chart": None}
    
    # 3. 获取所有图片文件
    image_files = []
    for file in os.listdir(images_path):
        if file.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.gif', '.webp')):
            file_path = os.path.join(images_path, file)
            image_files.append(file_path)
    
    if not image_files:
        print(f"警告: {images_path} 中未找到图片文件")
        return {"product_image": None, "distribution_chart": None}
    
    print(f"找到 {len(image_files)} 张图片")
    
    # 4. 基于图像内容分类
    distribution_chart = None
    product_image = None
    
    for img_path in image_files:
        if is_light_distribution_image(img_path):
            if distribution_chart is None:
                distribution_chart = img_path
                print(f"识别为配光图: {os.path.basename(img_path)}")
        else:
            if product_image is None:
                product_image = img_path
                print(f"识别为产品图: {os.path.basename(img_path)}")
    
    # 5. 降级策略
    if not product_image and image_files:
        product_image = image_files[0]
        print(f"降级策略: 使用第一张图作为产品图: {os.path.basename(product_image)}")
    
    if not distribution_chart and len(image_files) >= 2:
        distribution_chart = image_files[1]
        print(f"降级策略: 使用第二张图作为配光图: {os.path.basename(distribution_chart)}")
    elif not distribution_chart and image_files and product_image != image_files[0]:
        distribution_chart = image_files[0]
    
    return {
        "product_image": product_image,
        "distribution_chart": distribution_chart
    }

# ---------------------- 关键修复：提取正确的产品ID ----------------------
def extract_product_id(source_file_value):
    """
    从 source_file 字段值中提取正确的产品ID
    处理格式：zPhTTuOQ0qN6DJJ825XFw\\auto\\9zPhTTuOQ0qN6DJJ825XFw.json
    应该提取：9zPhTTuOQ0qN6DJJ825XFw（最后一个路径部分，去掉.json后缀）
    """
    if not source_file_value:
        return None
    
    print(f"原始 source_file 值: {source_file_value}")
    
    # 情况1：包含路径分隔符
    if '\\' in source_file_value:
        # 取最后一个路径部分，然后去掉 .json 后缀
        parts = source_file_value.split('\\')
        last_part = parts[-1]  # 获取最后一个部分
        
        # 去掉 .json 后缀（如果存在）
        if last_part.endswith('.json'):
            product_id = last_part.replace('.json', '')
            print(f"提取产品ID: {last_part} -> {product_id}")
            return product_id
        else:
            print(f"使用最后一个路径部分作为产品ID: {last_part}")
            return last_part
    
    # 情况2：直接以 .json 结尾
    elif source_file_value.endswith('.json'):
        product_id = source_file_value.replace('.json', '')
        print(f"从JSON文件名提取产品ID: {source_file_value} -> {product_id}")
        return product_id
    
    # 情况3：直接就是产品ID
    else:
        print(f"直接使用产品ID: {source_file_value}")
        return source_file_value

# ---------------------- 数据类型检查和转换函数 ----------------------
def check_milvus_schema(collection_name="lighting_products"):
    """检查 Milvus 集合的字段数据类型"""
    try:
        collection = Collection(collection_name)
        collection.load()
        
        # 获取集合 schema
        schema = collection.schema
        print("Milvus 集合字段类型信息:")
        for field in schema.fields:
            print(f"  {field.name}: {field.dtype} (primary: {field.is_primary})")
        
        return schema
    except Exception as e:
        print(f"获取 schema 失败: {e}")
        return None

def get_candidate_product_ids_v2(brand_filter=None, min_power=None, max_power=None, 
                                color_temp=None, ip_rating=None, cri_min=None):
    """
    修复版：阶段1：按结构化参数筛选候选产品ID
    处理数据类型问题
    """
    try:
        collection = Collection("lighting_products")
        collection.load()
        print("Milvus 集合加载成功")
    except Exception as e:
        print(f"Milvus 集合加载失败: {e}")
        return []
    
    # 构建结构化筛选条件（更安全的构建方式）
    conditions = []
    
    if brand_filter:
        conditions.append(f"brand == '{brand_filter}'")
    
    if min_power is not None:
        conditions.append(f"rated_power_w >= {float(min_power)}")
    
    if max_power is not None:
        conditions.append(f"rated_power_w <= {float(max_power)}")
    
    if color_temp:
        conditions.append(f"color_temperature_k == {int(color_temp)}")
    
    if ip_rating:
        conditions.append(f"ip_rating == '{ip_rating}'")
    
    if cri_min is not None:
        conditions.append(f"cri_ra >= {int(cri_min)}")
    
    expr_str = " and ".join(conditions) if conditions else ""
    
    if not expr_str:
        print("警告：没有设置筛选条件，将返回所有产品")
        expr_str = "1 == 1"
    
    print(f"结构化筛选条件: {expr_str}")
    
    try:
        # 查询符合条件的产品ID
        candidate_results = collection.query(
            expr=expr_str,
            output_fields=["product_id"]
        )
        
        candidate_ids = list({item["product_id"] for item in candidate_results})
        print(f"阶段1完成：找到 {len(candidate_ids)} 个候选产品")
        return candidate_ids
        
    except Exception as e:
        print(f"候选产品筛选失败: {e}")
        # 降级处理：返回空列表或尝试其他方法
        return []

def search_in_candidates_v2(query_vector, candidate_ids, top_k=5):
    """
    修复版：阶段2：在候选产品集中进行向量检索
    处理数据类型问题
    """
    try:
        collection = Collection("lighting_products")
        collection.load()
    except Exception as e:
        print(f"Milvus 集合加载失败: {e}")
        return []
    
    if not candidate_ids:
        print("候选产品集为空，无法进行向量检索")
        return []
    
    # 检查 product_id 字段类型并构建正确的表达式
    try:
        schema = check_milvus_schema()
        product_id_field = next((f for f in schema.fields if f.name == "product_id"), None)
        
        if product_id_field:
            print(f"product_id 字段类型: {product_id_field.dtype}")
            
            # 根据字段类型构建正确的表达式
            if str(product_id_field.dtype) in ['VarChar', 'VARCHAR']:
                # 字符串类型：需要引号
                ids_str = ",".join([f"'{pid}'" for pid in candidate_ids])
                expr_str = f"product_id in [{ids_str}]"
            else:
                # 数值类型：不需要引号
                ids_str = ",".join([str(pid) for pid in candidate_ids])
                expr_str = f"product_id in [{ids_str}]"
                
            print(f"构建的查询表达式: {expr_str}")
        else:
            # 默认处理：假设是字符串类型
            ids_str = ",".join([f"'{pid}'" for pid in candidate_ids])
            expr_str = f"product_id in [{ids_str}]"
        
    except Exception as e:
        print(f"schema 检查失败，使用默认处理: {e}")
        # 默认处理：假设是字符串类型
        ids_str = ",".join([f"'{pid}'" for pid in candidate_ids])
        expr_str = f"product_id in [{ids_str}]"
    
    # 限制候选集大小，避免表达式过长
    if len(candidate_ids) > 1000:
        print(f"候选集过大 ({len(candidate_ids)})，仅使用前1000个")
        candidate_ids = candidate_ids[:1000]
        ids_str = ",".join([f"'{pid}'" for pid in candidate_ids])
        expr_str = f"product_id in [{ids_str}]"
    
    print(f"在 {len(candidate_ids)} 个候选产品中进行向量检索")
    
    # 执行向量检索
    search_params = {"metric_type": "L2", "params": {"nprobe": 10}}
    
    try:
        results = collection.search(
            data=[query_vector],
            anns_field="description_vector",
            param=search_params,
            limit=min(top_k, len(candidate_ids)),
            expr=expr_str,
            output_fields=[
                "product_id", "model", "brand", "rated_power_w", 
                "color_temperature_k", "source_file", "description",
                "total_luminous_flux_lm", "efficacy_lm_w", "cri_ra",
                "installation_method", "housing_material", "ip_rating"
            ]
        )
        
        return results[0]
        
    except Exception as e:
        print(f"候选集向量检索失败: {e}")
        # 降级方案：不使用表达式过滤，直接检索所有
        print("尝试降级方案：不使用候选集过滤...")
        try:
            results = collection.search(
                data=[query_vector],
                anns_field="description_vector",
                param=search_params,
                limit=top_k,
                output_fields=[
                    "product_id", "model", "brand", "rated_power_w", 
                    "color_temperature_k", "source_file", "description"
                ]
            )
            return results[0]
        except Exception as e2:
            print(f"降级方案也失败: {e2}")
            return []

# ---------------------- 两阶段混合查询函数 ----------------------
def two_stage_hybrid_search(query_text, embeddings, top_k=5, **struct_filters):
    """
    两阶段混合查询：结构化筛选→候选集向量检索
    """
    print("=" * 60)
    print("开始两阶段混合查询")
    print("=" * 60)
    
    # 首先检查 Milvus schema
    check_milvus_schema()
    
    # 阶段1：结构化筛选候选产品
    print("阶段1: 按结构化参数筛选候选产品...")
    candidate_ids = get_candidate_product_ids_v2(**struct_filters)
    
    if not candidate_ids:
        print("无符合条件的候选产品，查询终止")
        return []
    
    # 阶段2：在候选集中进行向量检索
    print("\n阶段2: 在候选集中进行向量相似度检索...")
    query_vector = generate_query_vector(query_text, embeddings)
    search_results = search_in_candidates_v2(query_vector, candidate_ids, top_k)
    
    if not search_results:
        print("向量检索未找到匹配结果")
        return []
    
    # 处理检索结果
    final_results = []
    for i, hit in enumerate(search_results):
        result = hit.entity.to_dict()
        result["distance"] = hit.distance
        result["similarity"] = 1 - hit.distance
        result["rank"] = i + 1
        
        # 查找对应的图片
        source_file = result.get("source_file", "")
        if source_file:
            product_id_from_file = extract_product_id(source_file)
            if product_id_from_file:
                print(f"查找图片，产品ID: {product_id_from_file}")
                image_info = find_product_images(product_id_from_file)
                result.update(image_info)
            else:
                result.update({"product_image": None, "distribution_chart": None})
        else:
            result.update({"product_image": None, "distribution_chart": None})
        
        final_results.append(result)
    
    print(f"\n查询完成，找到 {len(final_results)} 个匹配产品")
    return final_results

# ---------------------- 显示函数 ----------------------
def display_lighting_table_with_images(results):
    """以表格形式展示灯具推荐清单"""
    if not results:
        print("没有找到匹配的产品")
        return
    
    # 设置中文字体
    plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
    plt.rcParams['axes.unicode_minus'] = False
    
    n_results = len(results)
    fig = plt.figure(figsize=(16, 6 * n_results))
    
    for i, result in enumerate(results):
        gs = plt.GridSpec(2, 2, figure=fig, hspace=0.3, wspace=0.2)
        
        # 产品图
        ax1 = fig.add_subplot(gs[0, 0])
        img_path = result.get("product_image")
        if img_path and os.path.exists(img_path):
            try:
                img = Image.open(img_path)
                ax1.imshow(np.array(img))
                ax1.set_title("产品外观图", fontsize=12, fontweight='bold')
            except Exception as e:
                ax1.text(0.5, 0.5, f"图片加载失败", ha='center', va='center')
        else:
            ax1.text(0.5, 0.5, "产品图未找到", ha='center', va='center')
        ax1.axis('off')
        
        # 配光曲线图
        ax2 = fig.add_subplot(gs[0, 1])
        dist_path = result.get("distribution_chart")
        if dist_path and os.path.exists(dist_path):
            try:
                dist_img = Image.open(dist_path)
                ax2.imshow(np.array(dist_img))
                ax2.set_title("配光曲线图", fontsize=12, fontweight='bold')
            except Exception as e:
                ax2.text(0.5, 0.5, f"配光图加载失败", ha='center', va='center')
        else:
            ax2.text(0.5, 0.5, "配光曲线图未找到", ha='center', va='center')
        ax2.axis('off')
        
        # 产品信息文本
        ax3 = fig.add_subplot(gs[1, :])
        ax3.axis('off')
        
        info_text = (
            f"排名: #{result.get('rank', i+1)} | 相似度: {result.get('similarity', 0):.3f}\n"
            f"产品型号: {result.get('model', 'N/A')}\n"
            f"品牌: {result.get('brand', 'N/A')}\n"
            f"功率: {result.get('rated_power_w', 'N/A')}W | "
            f"光通量: {result.get('total_luminous_flux_lm', 'N/A')}lm\n"
            f"光效: {result.get('efficacy_lm_w', 'N/A')}lm/W | "
            f"色温: {result.get('color_temperature_k', 'N/A')}K\n"
            f"显色指数: {result.get('cri_ra', 'N/A')} | "
            f"防护等级: {result.get('ip_rating', 'N/A')}\n"
            f"安装方式: {result.get('installation_method', 'N/A')}"
        )
        
        ax3.text(0.02, 0.98, info_text, fontsize=11, verticalalignment='top',
                bbox=dict(boxstyle="round,pad=0.5", facecolor="lightgray", alpha=0.8))
    
    plt.suptitle("灯具推荐清单（两阶段混合查询）", fontsize=16, fontweight='bold')
    plt.tight_layout()
    plt.show()

# ---------------------- 主程序 ----------------------
if __name__ == "__main__":
    # 1. 初始化连接
    print("初始化系统连接...")
    if not init_milvus_connection():
        exit(1)
    
    # 2. 初始化嵌入模型
    print("初始化嵌入模型...")
    embeddings = init_embeddings()
    
    # 3. 执行两阶段混合查询
    print("\n执行两阶段混合查询...")
    
    # 先尝试简单的查询，逐步调试
    query_results = two_stage_hybrid_search(
        query_text="LED灯具",
        embeddings=embeddings,
        min_power=10,        # 简单的功率条件
        top_k=3              # 返回少量结果
    )
    
    if not query_results:
        print("未找到匹配的产品，尝试调试模式...")
        
        # 调试：检查集合中是否有数据
        try:
            collection = Collection("lighting_products")
            collection.load()
            count = collection.num_entities
            print(f"集合中的实体数量: {count}")
            
            # 尝试直接查询一些样本数据
            sample_data = collection.query(expr="1 == 1", limit=5)
            print("样本数据:", sample_data)
            
        except Exception as e:
            print(f"调试查询失败: {e}")
        
        exit(0)
    
    print(f"找到 {len(query_results)} 个匹配产品")
    
    # 4. 显示结果
    display_lighting_table_with_images(query_results)
    
    # 5. 打印详细结果
    print("\n详细搜索结果:")
    for result in query_results:
        source_file = result.get("source_file", "")
        product_id = extract_product_id(source_file) if source_file else ""
        
        print(f"\n#{result.get('rank')} {result.get('model', '未知型号')} ({result.get('brand', '未知品牌')})")
        print(f"   相似度: {result.get('similarity', 0):.3f}")
        print(f"   功率: {result.get('rated_power_w', 'N/A')}W")
        print(f"   源文件: {source_file}")
        print(f"   产品ID: {product_id}")