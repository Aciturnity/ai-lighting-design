import os
import numpy as np
import json
from PIL import Image, ImageDraw, ImageFont
from pymilvus import connections, Collection
import re

# 设置中文字体支持
def get_font(size=12):
    """获取支持中文的字体"""
    font_paths = [
        "C:/Windows/Fonts/simhei.ttf",          # Windows 黑体
        "C:/Windows/Fonts/msyh.ttc",           # Windows 微软雅黑
        "/Library/Fonts/Arial Unicode.ttf",    # Mac 系统字体
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"  # Linux 系统字体
    ]
    
    for path in font_paths:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except:
                continue
    
    return ImageFont.load_default()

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

def validate_image_path(image_path, search_dirs=None):
    """验证并修复图片路径"""
    if not image_path:
        return None
    
    # 默认搜索目录（使用原始字符串避免转义问题）
    default_search_dirs = [
        r"D:\Backup\Desktop\code\灯具图片和配光曲线图",
        os.path.dirname(os.path.abspath(__file__)),  # 当前脚本所在目录
    ]
    search_dirs = search_dirs or default_search_dirs
    
    # 直接验证原始路径
    if os.path.exists(image_path):
        return image_path
    
    # 拼接搜索目录验证
    for dir_path in search_dirs:
        if not os.path.exists(dir_path):
            continue
        possible_path = os.path.join(dir_path, os.path.basename(image_path))
        if os.path.exists(possible_path):
            return possible_path
    
    print(f"无法找到图片: {image_path}")
    return None

def structured_search_from_json(search_params):
    """
    根据JSON格式参数进行结构化检索
    :param search_params: JSON格式的搜索参数，支持以下字段：
        {
            "brand": "OPPLE",           # 品牌筛选（可选）
            "min_power": 35,            # 最小功率（可选）
            "max_power": 100,           # 最大功率（可选）
            "min_flux": 3000,           # 最小光通量（可选）
            "max_flux": null,           # 最大光通量（可选）
            "min_color_temp": 3000,     # 最小色温（可选）
            "max_color_temp": 6000,     # 最大色温（可选）
            "top_k": 10,                # 返回结果数量（可选，默认10）
            "sort_by": "power",         # 排序方式：power/flux/color_temp（可选）
            "sort_order": "desc"        # 排序顺序：asc/desc（可选）
        }
    :return: 检索结果列表
    """
    try:
        collection = Collection("lighting_products_with_images")
        collection.load()
        print("Milvus 集合加载成功")
    except Exception as e:
        print(f"Milvus 集合加载失败: {e}")
        return []
    
    # 构建筛选条件
    conditions = []
    
    # 品牌筛选
    if search_params.get("brand"):
        brand = search_params["brand"].strip()
        if brand:
            conditions.append(f"brand == '{brand}'")
    
    # 功率范围筛选
    min_power = search_params.get("min_power")
    if min_power is not None:
        conditions.append(f"rated_power_w >= {float(min_power)}")
    
    max_power = search_params.get("max_power")
    if max_power is not None:
        conditions.append(f"rated_power_w <= {float(max_power)}")
    
    # 光通量范围筛选
    min_flux = search_params.get("min_flux")
    if min_flux is not None:
        conditions.append(f"total_luminous_flux_lm >= {float(min_flux)}")
    
    max_flux = search_params.get("max_flux")
    if max_flux is not None:
        conditions.append(f"total_luminous_flux_lm <= {float(max_flux)}")
    
    # 色温范围筛选
    min_color_temp = search_params.get("min_color_temp")
    if min_color_temp is not None:
        conditions.append(f"color_temperature_k >= {float(min_color_temp)}")
    
    max_color_temp = search_params.get("max_color_temp")
    if max_color_temp is not None:
        conditions.append(f"color_temperature_k <= {float(max_color_temp)}")
    
    # 构建表达式
    expr_str = " and ".join(conditions) if conditions else "1 == 1"
    print(f"结构化筛选条件: {expr_str}")
    
    # 获取排序字段
    sort_field_map = {
        "power": "rated_power_w",
        "flux": "total_luminous_flux_lm", 
        "color_temp": "color_temperature_k"
    }
    
    sort_by = search_params.get("sort_by")
    sort_order = search_params.get("sort_order", "asc")
    
    if sort_by and sort_by in sort_field_map:
        order_by_expr = f"{sort_field_map[sort_by]} {sort_order}"
        print(f"排序方式: {order_by_expr}")
    else:
        order_by_expr = None
    
    # 获取结果数量
    top_k = search_params.get("top_k", 10)
    
    try:
        # 执行查询
        results = collection.query(
            expr=expr_str,
            output_fields=[
                "model", "brand", "rated_power_w", "color_temperature_k", 
                "total_luminous_flux_lm", "product_image_path", "curve_image_path"
            ],
            limit=top_k,
            order_by=order_by_expr
        )
        
        final_results = []
        for result in results:
            product_image = validate_image_path(result.get("product_image_path", ""))
            distribution_chart = validate_image_path(result.get("curve_image_path", ""))
            
            final_results.append({
                "model": result.get("model", "未知型号"),  # 直接从Milvus获取型号
                "brand": result.get("brand", ""),
                "product_image": product_image,
                "distribution_chart": distribution_chart,
                "rated_power_w": result.get("rated_power_w", "N/A"),
                "total_luminous_flux_lm": result.get("total_luminous_flux_lm", "N/A"),
                "color_temperature_k": result.get("color_temperature_k", "N/A")
            })
        
        print(f"找到 {len(final_results)} 个匹配产品")
        return final_results
        
    except Exception as e:
        print(f"结构化检索失败: {e}")
        return []

def parse_search_params(json_str):
    """
    解析JSON格式的搜索参数
    :param json_str: JSON字符串或字典
    :return: 解析后的参数字典
    """
    if isinstance(json_str, dict):
        return json_str
    
    try:
        if isinstance(json_str, str):
            return json.loads(json_str)
        else:
            return {}
    except json.JSONDecodeError as e:
        print(f"JSON解析错误: {e}")
        return {}

# ---------------------- 核心修复：图片绘制逻辑 ----------------------
def draw_highres_table(search_results, output_path="lighting_table.png", dpi=300):
    """绘制表格（修复型号列居中对齐）"""
    if not search_results:
        print("没有检索结果可显示")
        return None
    
    # 表格配置（保持不变）
    cols = 6
    rows = len(search_results) + 1  # 表头+内容
    cell_width = [200, 280, 120, 140, 120, 200]  # 灯具图片列加宽
    cell_height = 180  # 增加单元格高度
    margin = 40
    line_width = 1  # 细线边框
    
    # 高DPI缩放（保持不变）
    scale_factor = dpi / 96  # 标准屏幕DPI为96
    total_width = int(sum(cell_width) * scale_factor) + margin * 2
    total_height = int(cell_height * rows * scale_factor) + margin * 2
    cell_width_scaled = [int(w * scale_factor) for w in cell_width]
    cell_height_scaled = int(cell_height * scale_factor)
    margin_scaled = int(margin * scale_factor)
    
    # 创建空白图像（保持不变）
    table_img = Image.new('RGB', (total_width, total_height), color='white')
    draw = ImageDraw.Draw(table_img)
    
    # 字体（保持不变）
    header_font = get_font(int(14 * scale_factor))
    content_font = get_font(int(12 * scale_factor))
    title_font = get_font(int(20 * scale_factor))
    
    # 绘制标题（保持不变）
    title = "灯具推荐清单表"
    title_bbox = draw.textbbox((0, 0), title, font=title_font)
    title_x = (total_width - (title_bbox[2] - title_bbox[0])) // 2
    draw.text((title_x, margin_scaled // 2), title, font=title_font, fill='black')
    
    # 绘制表头（保持不变）
    headers = ["灯具图片", "灯具型号", "功率(W)", "光通量(lm)", "色温(K)", "配光曲线"]
    y = margin_scaled + (title_bbox[3] - title_bbox[1]) + 10 * scale_factor
    for col in range(cols):
        x = margin_scaled + sum(cell_width_scaled[:col])
        draw.rectangle(
            [x, y, x + cell_width_scaled[col], y + cell_height_scaled],
            fill='#e6f2ff', outline='#80b3ff', width=line_width
        )
        text = headers[col]
        text_bbox = draw.textbbox((0, 0), text, font=header_font)
        text_x = x + (cell_width_scaled[col] - (text_bbox[2]-text_bbox[0])) // 2
        text_y = y + (cell_height_scaled - (text_bbox[3]-text_bbox[1])) // 2
        draw.text((text_x, text_y), text, font=header_font, fill='black')
    
    # 绘制表格内容（修复型号列居中对齐）
    for row_idx, result in enumerate(search_results):
        y = margin_scaled + (title_bbox[3]-title_bbox[1]) + 10*scale_factor + cell_height_scaled + line_width + row_idx*(cell_height_scaled + line_width)
        bg_color = 'white' if row_idx % 2 == 0 else '#f9f9f9'
        
        for col in range(cols):
            x = margin_scaled + sum(cell_width_scaled[:col])
            draw.rectangle(
                [x, y, x + cell_width_scaled[col], y + cell_height_scaled],
                fill=bg_color, outline='#cccccc', width=line_width
            )
            
            if col == 0:  # 灯具图片（保持不变）
                img_path = result.get("product_image")
                if img_path and os.path.exists(img_path):
                    try:
                        with Image.open(img_path) as img:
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
                        draw.text(
                            (x + 10*scale_factor, y + cell_height_scaled//2),
                            f"加载失败", font=content_font, fill='red'
                        )
                else:
                    draw.text(
                        (x + 10*scale_factor, y + cell_height_scaled//2),
                        "无图片", font=content_font, fill='gray'
                    )
            
            elif col == 1:  # 灯具型号（水平垂直居中对齐）
                model = result.get("model", "未知型号")
                # 处理多行文本
                lines = model.split('\n')  # 优先按显式换行符分割
                if len(lines) == 1:
                    # 自动换行（优化字符宽度计算）
                    max_chars_per_line = int(cell_width_scaled[col] / (9 * scale_factor))  # 字符宽度估算优化
                    lines = [model[i:i+max_chars_per_line] for i in range(0, len(model), max_chars_per_line)]
                
                # 垂直居中计算
                line_height = int(20 * scale_factor)  # 单行高度
                total_text_height = len(lines) * line_height
                text_start_y = y + (cell_height_scaled - total_text_height) // 2  # 垂直居中起始点
                
                # 水平居中绘制每行文本
                for i, line in enumerate(lines):
                    text_bbox = draw.textbbox((0, 0), line, font=content_font)
                    text_width = text_bbox[2] - text_bbox[0]
                    text_x = x + (cell_width_scaled[col] - text_width) // 2  # 水平居中
                    text_y = text_start_y + i * line_height
                    draw.text((text_x, text_y), line, font=content_font, fill='black')
            
            # 其他列保持居中对齐（功率/光通量/色温/配光曲线）
            elif col == 2:  # 功率(W)
                text = str(result.get("rated_power_w", "N/A"))
                text_bbox = draw.textbbox((0,0), text, font=content_font)
                text_x = x + (cell_width_scaled[col] - (text_bbox[2]-text_bbox[0])) // 2
                text_y = y + (cell_height_scaled - (text_bbox[3]-text_bbox[1])) // 2
                draw.text((text_x, text_y), text, font=content_font, fill='black')
            
            elif col == 3:  # 光通量(lm)
                text = str(result.get("total_luminous_flux_lm", "N/A"))
                text_bbox = draw.textbbox((0,0), text, font=content_font)
                text_x = x + (cell_width_scaled[col] - (text_bbox[2]-text_bbox[0])) // 2
                text_y = y + (cell_height_scaled - (text_bbox[3]-text_bbox[1])) // 2
                draw.text((text_x, text_y), text, font=content_font, fill='black')
            
            elif col == 4:  # 色温(K)
                text = str(result.get("color_temperature_k", "N/A"))
                text_bbox = draw.textbbox((0,0), text, font=content_font)
                text_x = x + (cell_width_scaled[col] - (text_bbox[2]-text_bbox[0])) // 2
                text_y = y + (cell_height_scaled - (text_bbox[3]-text_bbox[1])) // 2
                draw.text((text_x, text_y), text, font=content_font, fill='black')
            
            elif col == 5:  # 配光曲线（保持不变）
                curve_path = result.get("distribution_chart")
                if curve_path and os.path.exists(curve_path):
                    try:
                        with Image.open(curve_path) as img:
                            padding = 10 * scale_factor
                            max_width = cell_width_scaled[col] - 2*padding
                            max_height = cell_height_scaled - 2*padding
                            img_ratio = min(max_width/img.width, max_height/img.height)
                            new_size = (int(img.width*img_ratio), int(img.height*img_ratio))
                            img_resized = img.resize(new_size, Image.Resampling.LANCZOS)
                            img_x = x + padding + (max_width - new_size[0])//2
                            img_y = y + padding + (max_height - new_size[1])//2
                            table_img.paste(img_resized, (int(img_x), int(img_y)))
                    except Exception as e:
                        draw.text(
                            (x + 10*scale_factor, y + cell_height_scaled//2),
                            "曲线加载失败", font=content_font, fill='red'
                        )
                else:
                    draw.text(
                        (x + 10*scale_factor, y + cell_height_scaled//2),
                        "无曲线", font=content_font, fill='gray'
                    )
    
    # 保存图片
    table_img.save(output_path, dpi=(dpi, dpi))
    print(f"表格已保存至: {os.path.abspath(output_path)}")
    table_img.show()
    return table_img

# 主程序
if __name__ == "__main__":
    # 初始化连接
    if not init_milvus_connection():
        exit(1)
    
    # 示例：使用JSON格式参数
    search_params = {
        "brand": "OPPLE",
        "min_power": 35,
        "max_power": 100,
        "min_flux": 3000,
        "top_k": 4
    }
    
    print(f"查询参数: {json.dumps(search_params, indent=2, ensure_ascii=False)}")
    
    # 执行查询
    search_results = structured_search_from_json(search_params)
    
    if not search_results:
        print("未找到匹配产品")
        exit(0)
    
    # 显示检索到的产品信息（包含model字段）
    print("\n检索到的产品信息:")
    for i, result in enumerate(search_results, 1):
        print(f"{i}. 型号: {result['model']}, 功率: {result['rated_power_w']}W, "
              f"光通量: {result['total_luminous_flux_lm']}lm, "
              f"色温: {result['color_temperature_k']}K")
    
    # 生成表格
    draw_highres_table(search_results)