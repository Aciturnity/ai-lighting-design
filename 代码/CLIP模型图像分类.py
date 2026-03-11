import os
import shutil
from PIL import Image
import torch
from transformers import CLIPModel, CLIPProcessor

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
        
        # 判断是否为配光曲线图
        is_distribution = max_prob_idx == 1
        is_product = max_prob_idx == 0
        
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

def find_product_images(source_file_id, base_path, clip_model=None, clip_processor=None):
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
        # 1-2张图：正常处理，直接用CLIP分类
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
        # 3张图以上：创建额外目录，但遍历所有图片寻找真正的产品图和配光图
        print(f"检测到 {len(image_files)} 张图片，创建额外目录处理...")
        
        # 创建临时目录用于额外图片
        extra_dir = os.path.join(images_path, "extra_images")
        os.makedirs(extra_dir, exist_ok=True)
        
        product_image = None
        distribution_chart = None
        
        # 首先遍历所有图片，找出真正的产品图和配光图
        for img_path in image_files:
            if clip_model and clip_processor:
                classification = classify_image_with_clip(img_path, clip_model, clip_processor)
                print(f"图像分类: {os.path.basename(img_path)} - {classification['predicted_label']} (置信度: {classification['confidence']:.3f})")
                
                if classification["is_distribution"] and distribution_chart is None:
                    distribution_chart = img_path
                elif classification["is_product"] and product_image is None:
                    product_image = img_path
        
        # 如果通过分类找到了产品图和配光图，将其他图片移动到额外目录
        if product_image or distribution_chart:
            print("已找到产品图和/或配光曲线图，处理额外图片...")
            for img_path in image_files:
                if img_path != product_image and img_path != distribution_chart:
                    # 移动到额外目录
                    target_path = os.path.join(extra_dir, os.path.basename(img_path))
                    shutil.move(img_path, target_path)
                    extra_images.append(target_path)
        else:
            # 如果没找到，使用降级策略：选择前两张作为产品和配光图，其余作为额外图片
            print("未通过分类找到产品图和配光曲线图，使用降级策略...")
            product_image = image_files[0] if len(image_files) > 0 else None
            distribution_chart = image_files[1] if len(image_files) > 1 else None
            
            # 将其余图片移动到额外目录
            for i, img_path in enumerate(image_files):
                if i >= 2:  # 从第三张开始作为额外图片
                    target_path = os.path.join(extra_dir, os.path.basename(img_path))
                    shutil.move(img_path, target_path)
                    extra_images.append(target_path)
        
        print(f"已将 {len(extra_images)} 张图片移动到额外目录")
    
    # 5. 降级策略确保至少有一张产品图
    if not product_image and image_files:
        # 从所有图片中找回一张
        for img_path in image_files:
            if img_path not in extra_images:  # 不在额外目录中的图片
                product_image = img_path
                print(f"降级策略: 使用图片作为产品图: {os.path.basename(product_image)}")
                break
    
    return {
        "product_image": product_image,
        "distribution_chart": distribution_chart,
        "extra_images": extra_images
    }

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
            shutil.move(source_path, target_path)
    
    # 删除空目录
    if not os.listdir(extra_dir):
        os.rmdir(extra_dir)

def process_all_products_images():
    """处理所有产品的图像，分类后重命名并保存到目标目录"""
    
    # 初始化 CLIP 模型
    clip_model, clip_processor = init_clip_model()
    if not clip_model:
        print("CLIP 模型初始化失败，无法进行智能分类")
        return
    
    # 源目录和目标目录
    source_base_path = r"D:\Backup\桌面\lamp_products_md"
    target_base_path = r"D:\Backup\Desktop\code\灯具图片和配光曲线图"
    
    # 确保目标目录存在
    os.makedirs(target_base_path, exist_ok=True)
    
    # 获取所有产品文件夹
    product_folders = []
    for item in os.listdir(source_base_path):
        item_path = os.path.join(source_base_path, item)
        if os.path.isdir(item_path):
            # 检查是否有 auto/images 目录
            images_path = os.path.join(item_path, "auto", "images")
            if os.path.exists(images_path):
                product_folders.append(item)
    
    print(f"找到 {len(product_folders)} 个产品文件夹")
    
    # 处理每个产品
    processed_count = 0
    for product_folder in product_folders:
        product_id = product_folder
        print(f"\n=== 处理产品 {processed_count + 1}/{len(product_folders)}: {product_id} ===")
        
        try:
            # 查找产品图像
            image_results = find_product_images(product_folder, source_base_path, clip_model, clip_processor)
            
            # 创建目标产品目录
            target_product_dir = os.path.join(target_base_path, product_id)
            os.makedirs(target_product_dir, exist_ok=True)
            
            # 处理产品图片
            if image_results["product_image"]:
                source_image_path = image_results["product_image"]
                # 获取文件扩展名
                file_ext = os.path.splitext(source_image_path)[1]
                target_image_name = f"{product_id}灯具图片{file_ext}"
                target_image_path = os.path.join(target_product_dir, target_image_name)
                
                # 复制并重命名文件
                shutil.copy2(source_image_path, target_image_path)
                print(f"✓ 已保存产品图片: {target_image_name}")
            else:
                print("✗ 未找到产品图片")
            
            # 处理配光曲线图
            if image_results["distribution_chart"]:
                source_chart_path = image_results["distribution_chart"]
                file_ext = os.path.splitext(source_chart_path)[1]
                target_chart_name = f"{product_id}配光曲线图{file_ext}"
                target_chart_path = os.path.join(target_product_dir, target_chart_name)
                
                # 复制并重命名文件
                shutil.copy2(source_chart_path, target_chart_path)
                print(f"✓ 已保存配光曲线图: {target_chart_name}")
            else:
                print("✗ 未找到配光曲线图")
            
            # 处理额外图片（如果有）
            if image_results["extra_images"]:
                extra_dir = os.path.join(target_product_dir, "额外图片")
                os.makedirs(extra_dir, exist_ok=True)
                
                for i, extra_image_path in enumerate(image_results["extra_images"]):
                    file_ext = os.path.splitext(extra_image_path)[1]
                    target_extra_name = f"{product_id}额外图片_{i+1}{file_ext}"
                    target_extra_path = os.path.join(extra_dir, target_extra_name)
                    
                    shutil.copy2(extra_image_path, target_extra_path)
                
                print(f"✓ 已保存 {len(image_results['extra_images'])} 张额外图片")
            
            # 恢复额外图片到原位置（保持源目录不变）
            restore_extra_images(product_folder, source_base_path)
            
            processed_count += 1
            
        except Exception as e:
            print(f"处理产品 {product_id} 时出错: {e}")
            continue
    
    print(f"\n=== 处理完成！共处理了 {processed_count} 个产品 ===")
    print(f"所有图像已保存到: {target_base_path}")

# 主执行函数
if __name__ == "__main__":
    # 处理所有产品图像
    process_all_products_images()