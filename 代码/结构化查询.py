import os
import json
from pymilvus import connections, Collection, utility
import matplotlib.pyplot as plt
from PIL import Image
import numpy as np
import pandas as pd
import torch
import requests
from transformers import CLIPProcessor, CLIPModel

# 初始化 CLIP 模型
def init_clip_model():
    """初始化 CLIP 模型用于图像分类"""
    try:
        print("正在加载 CLIP 模型...")
        model = CLIPModel.from_pretrained("openai/clip-vit-base-patch32", use_safetensors=True)
        processor = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32", use_safetensors=True)
        print("CLIP 模型加载成功")
        return model, processor
    except Exception as e:
        print(f"CLIP 模型加载失败: {e}")
        return None, None

# 使用 CLIP 模型进行图像分类
def classify_image_with_clip(image_path, model, processor):
    """使用 CLIP 模型判断图像类型"""
    try:
        # 打开图像
        image = Image.open(image_path)
        
        # 定义分类文本
        text_list = [
            "a photo of a light product with text descriptions",
            "a photo of the luminous intensity distribution curve of a lighting fixture with a yellow luminous area",
            ]
        
        # 处理输入
        inputs = processor(text=text_list, images=image, return_tensors="pt", padding=True)
        
        # 模型预测
        with torch.no_grad():
            outputs = model(**inputs)
            logits_per_image = outputs.logits_per_image
            probs = logits_per_image.softmax(dim=1)
        
        # 获取预测结果
        max_prob_idx = probs.argmax().item()
        max_prob = probs[0][max_prob_idx].item()
        predicted_label = text_list[max_prob_idx]
        
        # 判断是否为配光曲线图（基于特定文本匹配）
        is_distribution = "luminous intensity distribution curve" in predicted_label.lower()
        is_product = any(keyword in predicted_label.lower() for keyword in 
                       ["light product", "lighting fixture", "lamp", "lighting equipment"])
        
        return {
            "is_product": is_product,
            "is_distribution": is_distribution,
            "confidence": max_prob,
            "predicted_label": predicted_label
        }
        
    except Exception as e:
        print(f"CLIP 图像分类失败 {os.path.basename(image_path)}: {e}")
        return {
            "is_product": False,
            "is_distribution": False,
            "confidence": 0.0,
            "predicted_label": "error"
        }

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

# ---------------------- 图片查找函数 ----------------------
def find_product_images(source_file_id, base_path=r"D:\Backup\桌面\lamp_products_md", clip_model=None, clip_processor=None):
    """
    根据 source_file_id 查找产品的图片和配光曲线图
    使用 CLIP 模型进行智能分类
    """
    # 1. 拼接正确的产品文件夹路径
    product_folder = os.path.join(base_path, source_file_id)
    if not os.path.exists(product_folder):
        print(f"警告: 产品文件夹不存在: {product_folder}")
        return {"product_image": None, "distribution_chart": None, "extra_images": []}
    
    # 2. 拼接图片目录
    images_path = os.path.join(product_folder, "auto", "images")
    if not os.path.exists(images_path):
        print(f"警告: 图片文件夹不存在: {images_path}")
        return {"product_image": None, "distribution_chart": None, "extra_images": []}
    
    # 3. 获取所有图片文件
    image_files = []
    for file in os.listdir(images_path):
        if file.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.gif', '.webp')):
            file_path = os.path.join(images_path, file)
            image_files.append(file_path)
    
    if not image_files:
        print(f"警告: {images_path} 中未找到图片文件")
        return {"product_image": None, "distribution_chart": None, "extra_images": []}
    
    print(f"找到 {len(image_files)} 张图片")
    
    # 4. 处理不同数量的图片情况
    extra_images = []
    
    if len(image_files) <= 2:
        # 1-2张图：正常处理
        product_image = None
        distribution_chart = None
        
        for img_path in image_files:
            if clip_model and clip_processor:
                # 使用 CLIP 模型分类
                classification = classify_image_with_clip(img_path, clip_model, clip_processor)
                print(f"图像分类: {os.path.basename(img_path)} - {classification['predicted_label']} (置信度: {classification['confidence']:.3f})")
                
                if classification["is_distribution"] and distribution_chart is None:
                    distribution_chart = img_path
                elif classification["is_product"] and product_image is None:
                    product_image = img_path
                else:
                    extra_images.append(img_path)
            else:
                # 降级处理：使用简单规则
                if "curve" in os.path.basename(img_path).lower() and distribution_chart is None:
                    distribution_chart = img_path
                elif product_image is None:
                    product_image = img_path
                else:
                    extra_images.append(img_path)
    
    else:
        # 3张图以上：创建额外目录处理
        print(f"检测到 {len(image_files)} 张图片，创建额外目录处理...")
        
        # 创建临时目录用于额外图片
        extra_dir = os.path.join(images_path, "extra_images")
        os.makedirs(extra_dir, exist_ok=True)
        
        product_image = None
        distribution_chart = None
        processed_count = 0
        
        for img_path in image_files:
            if processed_count < 2:  # 只处理前两张
                if clip_model and clip_processor:
                    classification = classify_image_with_clip(img_path, clip_model, clip_processor)
                    print(f"图像分类: {os.path.basename(img_path)} - {classification['predicted_label']} (置信度: {classification['confidence']:.3f})")
                    
                    if classification["is_distribution"] and distribution_chart is None:
                        distribution_chart = img_path
                        processed_count += 1
                    elif classification["is_product"] and product_image is None:
                        product_image = img_path
                        processed_count += 1
                    else:
                        # 移动到额外目录
                        target_path = os.path.join(extra_dir, os.path.basename(img_path))
                        os.rename(img_path, target_path)
                        extra_images.append(target_path)
                else:
                    # 简单规则处理
                    if "curve" in os.path.basename(img_path).lower() and distribution_chart is None:
                        distribution_chart = img_path
                        processed_count += 1
                    elif product_image is None:
                        product_image = img_path
                        processed_count += 1
                    else:
                        target_path = os.path.join(extra_dir, os.path.basename(img_path))
                        os.rename(img_path, target_path)
                        extra_images.append(target_path)
            else:
                # 直接移动到额外目录
                target_path = os.path.join(extra_dir, os.path.basename(img_path))
                os.rename(img_path, target_path)
                extra_images.append(target_path)
        
        print(f"已将 {len(extra_images)} 张图片移动到额外目录")
    
    # 5. 降级策略确保至少有一张产品图
    if not product_image and image_files:
        # 从所有图片或额外图片中找回一张
        candidate_images = extra_images if extra_images else image_files
        for img_path in candidate_images:
            if clip_model and clip_processor:
                classification = classify_image_with_clip(img_path, clip_model, clip_processor)
                if classification["is_product"]:
                    product_image = img_path
                    if img_path in extra_images:
                        extra_images.remove(img_path)
                    break
        
        # 如果还是找不到，使用第一张图
        if not product_image and candidate_images:
            product_image = candidate_images[0]
            if candidate_images[0] in extra_images:
                extra_images.remove(candidate_images[0])
            print(f"降级策略: 使用第一张图作为产品图: {os.path.basename(product_image)}")
    
    return {
        "product_image": product_image,
        "distribution_chart": distribution_chart,
        "extra_images": extra_images
    }

# ---------------------- 恢复额外图片函数 ----------------------
def restore_extra_images(source_file_id, base_path=r"D:\Backup\桌面\lamp_products_md"):
    """
    将额外目录中的图片恢复回原位置
    """
    product_folder = os.path.join(base_path, source_file_id)
    images_path = os.path.join(product_folder, "auto", "images")
    extra_dir = os.path.join(images_path, "extra_images")
    
    if not os.path.exists(extra_dir):
        return
    
    print(f"恢复额外图片到原位置: {source_file_id}")
    
    # 移动所有文件回原目录
    for file in os.listdir(extra_dir):
        source_path = os.path.join(extra_dir, file)
        target_path = os.path.join(images_path, file)
        
        if not os.path.exists(target_path):  # 避免覆盖
            os.rename(source_path, target_path)
    
    # 删除空目录
    if not os.listdir(extra_dir):
        os.rmdir(extra_dir)

# ---------------------- 提取产品ID ----------------------
def extract_product_id(source_file_value):
    """
    从 source_file 字段值中提取正确的产品ID
    """
    if not source_file_value:
        return None
    
    if '\\' in source_file_value:
        parts = source_file_value.split('\\')
        last_part = parts[-1]
        if last_part.endswith('.json'):
            return last_part.replace('.json', '')
        return last_part
    elif source_file_value.endswith('.json'):
        return source_file_value.replace('.json', '')
    else:
        return source_file_value

# ---------------------- 结构化检索函数 ----------------------
def structured_search(brand_filter=None, min_power=None, max_power=None, 
                     color_temp=None, ip_rating=None, cri_min=None,
                     min_flux=None, max_flux=None, min_efficacy=None,
                     installation_method=None, housing_material=None,
                     min_lifetime=None, top_k=10):
    """
    结构化检索函数
    """
    try:
        collection = Collection("lighting_products")
        collection.load()
        print("Milvus 集合加载成功")
    except Exception as e:
        print(f"Milvus 集合加载失败: {e}")
        return []
    
    # 构建结构化筛选条件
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
    
    if min_flux is not None:
        conditions.append(f"total_luminous_flux_lm >= {float(min_flux)}")
    
    if max_flux is not None:
        conditions.append(f"total_luminous_flux_lm <= {float(max_flux)}")
    
    if min_efficacy is not None:
        conditions.append(f"efficacy_lm_w >= {float(min_efficacy)}")
    
    if installation_method:
        conditions.append(f"installation_method == '{installation_method}'")
    
    if housing_material:
        conditions.append(f"housing_material == '{housing_material}'")
    
    if min_lifetime is not None:
        conditions.append(f"lifespan_hours >= {int(min_lifetime)}")
    
    expr_str = " and ".join(conditions) if conditions else "1 == 1"
    
    print(f"结构化筛选条件: {expr_str}")
    
    try:
        # 查询符合条件的产品
        results = collection.query(
            expr=expr_str,
            output_fields=[
                "product_id", "model", "brand", "rated_power_w", 
                "color_temperature_k", "source_file", "description",
                "total_luminous_flux_lm", "efficacy_lm_w", "cri_ra",
                "installation_method", "housing_material", "ip_rating",
                "lifespan_hours"
            ],
            limit=top_k
        )
        
        # 初始化 CLIP 模型
        clip_model, clip_processor = init_clip_model()
        
        # 处理检索结果
        final_results = []
        for i, result in enumerate(results):
            result["rank"] = i + 1
            
            # 查找对应的图片
            source_file = result.get("source_file", "")
            if source_file:
                product_id_from_file = extract_product_id(source_file)
                if product_id_from_file:
                    image_info = find_product_images(product_id_from_file, clip_model=clip_model, clip_processor=clip_processor)
                    result.update(image_info)
                    
                    # 完成后恢复额外图片
                    restore_extra_images(product_id_from_file)
                else:
                    result.update({"product_image": None, "distribution_chart": None, "extra_images": []})
            else:
                result.update({"product_image": None, "distribution_chart": None, "extra_images": []})
            
            final_results.append(result)
        
        print(f"结构化检索完成，找到 {len(final_results)} 个匹配产品")
        return final_results
        
    except Exception as e:
        print(f"结构化检索失败: {e}")
        return []

# ---------------------- 显示函数 ----------------------
def display_lighting_table_with_images(search_results, cols=2):
    """
    在单个图表中以网格布局展示多个产品的清单
    
    参数:
        search_results: 包含多个产品信息的列表
        cols: 每行显示的产品数量（默认2列）
    """
    if not search_results:
        print("没有找到匹配的产品")
        return

    # 设置中文字体
    plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
    plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题

    # 计算布局：行数 = 产品总数 / 列数（向上取整）
    rows = (len(search_results) + cols - 1) // cols
    fig = plt.figure(figsize=(6 * cols, 8 * rows))  # 动态调整画布大小
    fig.suptitle("灯具推荐清单（结构化检索 + CLIP图像分类）", fontsize=18, fontweight='bold', y=0.98)

    # 遍历每个产品，绘制到网格中
    for idx, result in enumerate(search_results):
        # 计算当前产品在网格中的位置（1-based索引）
        grid_pos = idx + 1
        ax = fig.add_subplot(rows, cols, grid_pos)
        ax.axis('off')  # 关闭子图坐标轴

        # ----------------------
        # 1. 产品图片区域（上半部分）
        # ----------------------
        img_container = ax.inset_axes([0.05, 0.55, 0.9, 0.4])  # [左, 下, 宽, 高]
        img_container.axis('off')

        # 产品外观图（左侧）
        product_img_ax = img_container.inset_axes([0, 0, 0.45, 1])
        product_img_ax.axis('off')
        product_img_path = result.get("product_image")
        if product_img_path and os.path.exists(product_img_path):
            try:
                product_img = Image.open(product_img_path).resize((200, 200))  # 统一图片大小
                product_img_ax.imshow(np.array(product_img))
                product_img_ax.set_title("产品外观图", fontsize=10, pad=5)
            except:
                product_img_ax.text(0.5, 0.5, "外观图\n加载失败", ha='center', va='center', fontsize=8)
        else:
            product_img_ax.text(0.5, 0.5, "无外观图", ha='center', va='center', fontsize=8)

        # 配光曲线图（右侧）
        dist_img_ax = img_container.inset_axes([0.55, 0, 0.45, 1])
        dist_img_ax.axis('off')
        dist_img_path = result.get("distribution_chart")
        if dist_img_path and os.path.exists(dist_img_path):
            try:
                dist_img = Image.open(dist_img_path).resize((200, 200))  # 统一图片大小
                dist_img_ax.imshow(np.array(dist_img))
                dist_img_ax.set_title("配光曲线图", fontsize=10, pad=5)
            except:
                dist_img_ax.text(0.5, 0.5, "配光图\n加载失败", ha='center', va='center', fontsize=8)
        else:
            dist_img_ax.text(0.5, 0.5, "无配光图", ha='center', va='center', fontsize=8)

        # ----------------------
        # 2. 产品信息区域（下半部分）
        # ----------------------
        info_ax = ax.inset_axes([0.05, 0.05, 0.9, 0.5])  # [左, 下, 宽, 高]
        info_ax.axis('off')

        # 信息文本（紧凑排列）
        info_text = (
            f"【排名: #{result.get('rank', idx+1)}】\n"
            f"型号: {result.get('model', 'N/A')}\n"
            f"品牌: {result.get('brand', 'N/A')}\n"
            f"功率: {result.get('rated_power_w', 'N/A')}W | 光通量: {result.get('total_luminous_flux_lm', 'N/A')}lm\n"
            f"色温: {result.get('color_temperature_k', 'N/A')}K | 显色指数: {result.get('cri_ra', 'N/A')}\n"
            f"防护等级: {result.get('ip_rating', 'N/A')} | 安装方式: {result.get('installation_method', 'N/A')}"
        )
        info_ax.text(0.02, 0.95, info_text, fontsize=9, verticalalignment='top',
                     bbox=dict(boxstyle="round,pad=0.3", facecolor="lightblue", alpha=0.5))

    # 调整布局并显示
    plt.tight_layout(pad=3.0)  # 增加整体边距
    plt.subplots_adjust(top=0.92)  # 为标题预留空间
    plt.show()


# ---------------------- 主程序 ----------------------
if __name__ == "__main__":
    # 1. 初始化连接
    print("初始化系统连接...")
    if not init_milvus_connection():
        exit(1)
    
    # 2. 执行结构化检索
    print("\n执行结构化检索...")
    
    # 示例检索条件
    search_results = structured_search(
        brand_filter="OPPLE",      # 品牌
        min_power=35,              # 最小功率
        max_power=100,             # 最大功率
        min_flux=3000,             # 最小光通量
        # ip_rating="IP65",          # 防护等级
        top_k=3                    # 返回结果数量
    )
    
    if not search_results:
        print("未找到匹配的产品")
        exit(0)
    
    print(f"找到 {len(search_results)} 个匹配产品")
    
    # 3. 显示结果
    display_lighting_table_with_images(search_results, cols=2)
    
    # 4. 打印详细结果
    print("\n详细搜索结果:")
    for result in search_results:
        source_file = result.get("source_file", "")
        product_id = extract_product_id(source_file) if source_file else ""
        
        print(f"\n#{result.get('rank')} {result.get('model', '未知型号')} ({result.get('brand', '未知品牌')})")
        print(f"   功率: {result.get('rated_power_w', 'N/A')}W")
        print(f"   光通量: {result.get('total_luminous_flux_lm', 'N/A')}lm")
        print(f"   色温: {result.get('color_temperature_k', 'N/A')}K")
        print(f"   防护等级: {result.get('ip_rating', 'N/A')}")
        print(f"   额外图片: {len(result.get('extra_images', []))}张")