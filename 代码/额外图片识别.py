import os
import shutil
from PIL import Image, ImageStat, ImageFilter, ImageEnhance

def detect_black_border(image, min_border_width=3, border_threshold=30):
    """检测图片左侧是否有完整的黑色矩形边框"""
    try:
        width, height = image.size
        # 仅检测左侧50%区域（产品区域）
        crop_width = min(width // 2, 500)  # 最多检测500px宽
        left_region = image.crop((0, 0, crop_width, height)).convert('L')
        
        # 二值化处理（突出黑色边框）
        thresholded = left_region.point(lambda p: p < border_threshold and 255)
        
        # 检测最外层边框
        pixels = thresholded.load()
        border_found = False
        
        # 检测顶部边框
        top_border = 0
        while top_border < height and sum(pixels[x, top_border] for x in range(crop_width)) < 255 * crop_width * 0.9:
            top_border += 1
        
        # 检测底部边框
        bottom_border = height - 1
        while bottom_border >= 0 and sum(pixels[x, bottom_border] for x in range(crop_width)) < 255 * crop_width * 0.9:
            bottom_border -= 1
        
        # 检测左侧边框
        left_border = 0
        while left_border < crop_width and sum(pixels[left_border, y] for y in range(height)) < 255 * height * 0.9:
            left_border += 1
        
        # 检测右侧边框（边框内边缘）
        right_border = crop_width - 1
        while right_border >= 0 and sum(pixels[right_border, y] for y in range(height)) < 255 * height * 0.9:
            right_border -= 1
        
        # 判断是否存在完整边框（四周边框均存在）
        border_width = min(top_border, height - bottom_border, left_border, crop_width - right_border)
        if border_width >= min_border_width and right_border > left_border and bottom_border > top_border:
            border_found = True
            border_area = (left_border, top_border, right_border, bottom_border)
            print(f"检测到黑色边框: 位置={border_area}, 宽度={border_width}px")
        else:
            print(f"未检测到完整边框 (顶部={top_border}, 底部={bottom_border}, 左侧={left_border}, 右侧={right_border})")
        
        return border_found, border_area if border_found else None
    except Exception as e:
        print(f"边框检测失败: {e}")
        return False, None

def is_light_inside_border(image, border_area):
    """检测边框内是否包含灯具（圆形LED灯珠阵列特征）"""
    try:
        # 提取边框内区域
        left, top, right, bottom = border_area
        border_inner = image.crop((left, top, right, bottom))
        width, height = border_inner.size
        
        # 转换为灰度图并增强对比度
        gray = border_inner.convert('L')
        contrast = ImageEnhance.Contrast(gray).enhance(2.0)
        
        # 检测圆形灯珠（通过圆形轮廓和高亮区域）
        # 1. 检测高亮区域（LED灯珠特征）
        light_areas = contrast.point(lambda p: p > 180 and 255)
        light_stat = ImageStat.Stat(light_areas)
        light_ratio = light_stat.sum[0] / (width * height * 255)  # 高亮区域比例
        
        # 2. 检测圆形轮廓（通过霍夫圆变换原理简化版）
        edges = contrast.filter(ImageFilter.FIND_EDGES)
        edge_stat = ImageStat.Stat(edges)
        edge_density = edge_stat.sum[0] / (width * height)
        
        # 3. 检测是否为圆形灯具（宽高比接近1）
        aspect_ratio = width / height
        
        # 综合判断：有高亮区域（灯珠）、边缘密度适中、接近圆形
        is_light = (light_ratio > 0.05) and (edge_density > 30 and edge_density < 150) and (0.8 < aspect_ratio < 1.2)
        print(f"边框内灯具检测: {'是' if is_light else '否'} (高亮区域比例: {light_ratio:.2%}, 边缘密度: {edge_density:.0f}, 宽高比: {aspect_ratio:.2f})")
        return is_light
    except Exception as e:
        print(f"边框内灯具检测失败: {e}")
        return False

def is_right_side_parameters(image):
    """检测右侧是否包含品牌标识和IP/Ik参数"""
    try:
        width, height = image.size
        right_region = image.crop((width // 2, 0, width, height)).convert('L')
        
        # 增强文字对比度
        contrast = ImageEnhance.Contrast(right_region).enhance(2.0)
        
        # 检测文字区域边缘密度（IP/Ik参数文字特征）
        edges = contrast.filter(ImageFilter.FIND_EDGES)
        edge_stat = ImageStat.Stat(edges)
        edge_density = edge_stat.sum[0] / (right_region.width * right_region.height)
        
        # IP/Ik参数区域通常有较高的边缘密度
        has_parameters = edge_density > 60
        print(f"右侧参数区域检测: {'是' if has_parameters else '否'} (边缘密度: {edge_density:.0f})")
        return has_parameters
    except Exception as e:
        print(f"右侧参数检测失败: {e}")
        return False

def is_target_light_image(image_path):
    """综合判断：左侧有黑色边框包围的灯具，右侧有参数"""
    try:
        with Image.open(image_path) as img:
            # 步骤1：检测左侧是否有黑色边框
            has_border, border_area = detect_black_border(img)
            if not has_border:
                return False
            
            # 步骤2：检测边框内是否有灯具特征
            has_light = is_light_inside_border(img, border_area)
            if not has_light:
                return False
            
            # 步骤3：检测右侧是否有参数标识
            has_parameters = is_right_side_parameters(img)
            
            return has_parameters
    except Exception as e:
        print(f"图片检测失败: {e}")
        return False

def process_extra_images(extra_images_dir):
    """处理单个产品的额外图片文件夹"""
    if not os.path.exists(extra_images_dir):
        print(f"额外图片文件夹不存在: {extra_images_dir}")
        return False
    
    product_dir = os.path.dirname(extra_images_dir)
    product_id = os.path.basename(product_dir)
    
    # 查找原灯具图片
    original_product_image = None
    for filename in os.listdir(product_dir):
        if filename.startswith(product_id) and "灯具图片" in filename:
            original_product_image = os.path.join(product_dir, filename)
            break
    
    if not original_product_image:
        print(f"未找到原灯具图片: {product_dir}")
        return False
    
    # 获取所有额外图片
    extra_images = [
        os.path.join(extra_images_dir, f) 
        for f in os.listdir(extra_images_dir) 
        if f.lower().endswith(('.png', '.jpg', '.jpeg'))
    ]
    
    if not extra_images:
        print("额外图片文件夹为空")
        return False
    
    # 遍历筛选目标灯具图片
    for img_path in extra_images:
        print(f"\n分析图片: {os.path.basename(img_path)}")
        
        # 判断是否为目标布局（带边框的灯具图片）
        if is_target_light_image(img_path):
            print(f"✅ 发现带边框的灯具图片: {os.path.basename(img_path)}")
            
            # 替换原灯具图片
            file_ext = os.path.splitext(img_path)[1]
            new_filename = f"{product_id}灯具图片{file_ext}"
            new_filepath = os.path.join(product_dir, new_filename)
            
            # 备份原文件
            shutil.copy2(original_product_image, f"{original_product_image}.backup")
            print(f"已备份原灯具图片")
            
            # 替换新文件
            shutil.copy2(img_path, new_filepath)
            print(f"已替换灯具图片为: {new_filename}")
            
            # 移除额外图片
            os.remove(img_path)
            print(f"已从额外图片中移除")
            
            # 清空空文件夹
            if not os.listdir(extra_images_dir):
                os.rmdir(extra_images_dir)
                print("额外图片文件夹已删除")
                
            return True
    
    print("未发现带边框的灯具图片")
    return False

def batch_process_extra_images(root_dir):
    """批量处理所有产品的额外图片文件夹"""
    processed_count = 0
    replaced_count = 0
    
    for product_id in os.listdir(root_dir):
        product_dir = os.path.join(root_dir, product_id)
        if not os.path.isdir(product_dir):
            continue
        
        extra_images_dir = os.path.join(product_dir, "额外图片")
        if os.path.exists(extra_images_dir) and os.listdir(extra_images_dir):
            print(f"\n=== 处理产品: {product_id} ===")
            processed_count += 1
            if process_extra_images(extra_images_dir):
                replaced_count += 1
    
    print(f"\n=== 批量处理完成 ===")
    print(f"共处理 {processed_count} 个产品 | 成功替换 {replaced_count} 个灯具图片")

if __name__ == "__main__":
    # 配置参数
    root_directory = r"D:\Backup\Desktop\code\灯具图片和配光曲线图"
    
    print(f"开始处理【带黑色边框的灯具图片】识别")
    print(f"根目录: {root_directory}")
    
    batch_process_extra_images(root_directory)
    print("\n=== 所有操作完成 ===")