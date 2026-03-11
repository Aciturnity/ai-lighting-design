# -*- coding: utf-8 -*-
"""
从 paddleOCR_output 直接解析产品数据 - 改进版
根据OCR数据结构规律动态提取品牌，不预设品牌列表
"""
import os
import json
import re
import ast
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple

BASE_DIR = r"c:\Users\lml\Desktop\项目汇总\AI内容生成平台\ai_note_generate-master (1)\ai_note_generate-master"
PADDLEOCR_OUTPUT_DIR = os.path.join(BASE_DIR, "paddleOCR_output")
LIGHT_PRODUCTS_DIR = os.path.join(BASE_DIR, "light_products")
PRODUCTS_EXPORT_DIR = os.path.join(BASE_DIR, "products_export")
FRONTEND_DATA_DIR = os.path.join(BASE_DIR, "frontend", "public", "data")

def parse_ocr_list(content: str) -> Optional[List[str]]:
    """解析OCR文件中的Python列表格式"""
    content = content.strip()
    try:
        if content.startswith('[') and content.endswith(']'):
            data = ast.literal_eval(content)
            if isinstance(data, list):
                return data
    except Exception:
        pass
    return None

def is_brand(item: str, ocr_list: List[str], idx: int) -> bool:
    """
    判断一个元素是否是品牌
    品牌列表：OPPLE, Anolis, ACA LIGHTING, AIRAM
    """
    if not isinstance(item, str):
        return False
    
    item = item.strip()
    if not item:
        return False
    
    item_upper = item.upper()
    
    known_brands = ['OPPLE', 'ANOLIS', 'ACA LIGHTING', 'AIRAM']
    for brand in known_brands:
        if item_upper == brand.upper():
            return True
    
    if item_upper in ['IP', 'IK', 'C∈', 'LED', 'LIGHTING.', 'LIGHTING', 'ACA']:
        return False
    
    if item.isdigit():
        return False
    
    if re.match(r'^[\d\-\.]+$', item):
        return False
    
    if 'Created by' in item or 'Technical' in item or 'Page' in item:
        return False
    
    if '光输出' in item or '光源种类' in item or '额定' in item or '搜寻' in item:
        return False
    
    if len(item) < 2 or len(item) > 30:
        return False
    
    if idx == 3:
        return True
    
    return False

def extract_brand(ocr_list: List[str]) -> Tuple[str, int]:
    """从OCR列表中提取品牌"""
    if len(ocr_list) > 3:
        candidate = ocr_list[3]
        if is_brand(candidate, ocr_list, 3):
            brand = candidate.strip()
            if len(ocr_list) > 4 and ocr_list[4].upper() == 'LIGHTING.':
                pass
            return brand, 3
    
    for i, item in enumerate(ocr_list):
        if i > 3 and i < 10:
            if is_brand(item, ocr_list, i):
                return item.strip(), i
    
    return "", -1

def extract_product_number(ocr_list: List[str]) -> str:
    """从OCR列表中提取产品编号"""
    if len(ocr_list) > 2:
        candidate = ocr_list[2]
        if isinstance(candidate, str) and candidate.strip().isdigit():
            return candidate.strip()
    
    for item in ocr_list:
        if isinstance(item, str):
            item = item.strip()
            if item.isdigit() and len(item) >= 6:
                return item
    return ""

def extract_model(ocr_list: List[str]) -> str:
    """从OCR列表中提取产品型号"""
    if len(ocr_list) > 1:
        model = ocr_list[1]
        if isinstance(model, str) and len(model.strip()) > 3:
            return model.strip()
    return ""

def extract_power(ocr_list: List[str]) -> str:
    """提取功率"""
    for i, item in enumerate(ocr_list):
        if not isinstance(item, str):
            continue
        item = item.strip()
        
        if item == '额定光源功率' and i + 1 < len(ocr_list):
            next_item = ocr_list[i + 1]
            if isinstance(next_item, str):
                match = re.search(r'([\d.]+)\s*瓦?', next_item)
                if match:
                    return match.group(1)
        
        if item == '总功率' and i + 1 < len(ocr_list):
            next_item = ocr_list[i + 1]
            if isinstance(next_item, str):
                match = re.search(r'([\d.]+)\s*瓦?', next_item)
                if match:
                    return match.group(1)
        
        if '系统功率' in item:
            match = re.search(r'([\d.]+)', item)
            if match:
                return match.group(1)
    
    return ""

def extract_flux(ocr_list: List[str]) -> str:
    """提取光通量"""
    for i, item in enumerate(ocr_list):
        if not isinstance(item, str):
            continue
        item = item.strip()
        
        if item == '总光通量' and i + 1 < len(ocr_list):
            next_item = ocr_list[i + 1]
            if isinstance(next_item, str):
                match = re.search(r'([\d.]+)\s*lm', next_item, re.IGNORECASE)
                if match:
                    return match.group(1)
    
    for item in ocr_list:
        if not isinstance(item, str):
            continue
        item = item.strip()
        
        if '总输出流明' in item:
            match = re.search(r'总输出流明[：:]?\s*([\d.]+)\s*lm', item, re.IGNORECASE)
            if match:
                return match.group(1)
        
        if '灯具总输出流明' in item:
            match = re.search(r'灯具总输出流明[：:]?\s*([\d.]+)\s*lm', item, re.IGNORECASE)
            if match:
                return match.group(1)
    
    return ""

def extract_cct(ocr_list: List[str]) -> str:
    """提取色温"""
    for i, item in enumerate(ocr_list):
        if not isinstance(item, str):
            continue
        item = item.strip()
        
        if item == 'CCT' and i + 1 < len(ocr_list):
            next_item = ocr_list[i + 1]
            if isinstance(next_item, str):
                match = re.search(r'(\d{3,4})\s*K?', next_item)
                if match:
                    cct = int(match.group(1))
                    if 2000 <= cct <= 10000:
                        return str(cct)
    return ""

def extract_cri(ocr_list: List[str]) -> str:
    """提取显色指数"""
    for i, item in enumerate(ocr_list):
        if not isinstance(item, str):
            continue
        item = item.strip()
        
        if item == 'CRI' and i + 1 < len(ocr_list):
            next_item = ocr_list[i + 1]
            if isinstance(next_item, str):
                match = re.search(r'(\d{2})', next_item)
                if match:
                    cri = int(match.group(1))
                    if 70 <= cri <= 99:
                        return str(cri)
    return ""

def extract_efficiency(ocr_list: List[str]) -> str:
    """提取光效"""
    for i, item in enumerate(ocr_list):
        if not isinstance(item, str):
            continue
        item = item.strip()
        
        if item == '光效' and i + 1 < len(ocr_list):
            next_item = ocr_list[i + 1]
            if isinstance(next_item, str):
                match = re.search(r'([\d.]+)\s*lm/W?', next_item, re.IGNORECASE)
                if match:
                    return match.group(1)
    return ""

def extract_lor(ocr_list: List[str]) -> str:
    """提取光输出比"""
    for i, item in enumerate(ocr_list):
        if not isinstance(item, str):
            continue
        item = item.strip()
        
        if item == 'LOR' and i + 1 < len(ocr_list):
            next_item = ocr_list[i + 1]
            if isinstance(next_item, str):
                match = re.search(r'([\d.]+)\s*%?', next_item)
                if match:
                    return match.group(1)
    return ""

def extract_ip_rating(ocr_list: List[str]) -> str:
    """提取防护等级"""
    for i, item in enumerate(ocr_list):
        if not isinstance(item, str):
            continue
        item = item.strip()
        
        if item.upper() == 'IP' and i + 1 < len(ocr_list):
            next_item = ocr_list[i + 1]
            if isinstance(next_item, str) and next_item.isdigit():
                return f"IP{next_item}"
        
        if 'IP:' in item.upper():
            match = re.search(r'IP[:\s]*(\d+)', item, re.IGNORECASE)
            if match:
                return f"IP{match.group(1)}"
    return ""

def extract_dimensions(ocr_list: List[str]) -> Dict[str, str]:
    """提取尺寸"""
    dimensions = {"长度": "", "宽度": "", "高度": ""}
    
    for item in ocr_list:
        if not isinstance(item, str):
            continue
        item = item.strip()
        
        if '长' in item and '毫米' in item:
            match = re.search(r'长[：:]\s*(\d+)\s*毫米', item)
            if match:
                dimensions['长度'] = match.group(1)
        elif '宽' in item and '毫米' in item:
            match = re.search(r'宽[：:]\s*(\d+)\s*毫米', item)
            if match:
                dimensions['宽度'] = match.group(1)
        elif '高' in item and '毫米' in item:
            match = re.search(r'高[：:]\s*(\d+)\s*毫米', item)
            if match:
                dimensions['高度'] = match.group(1)
    
    return dimensions

def extract_installation(ocr_list: List[str]) -> str:
    """提取安装方式"""
    for item in ocr_list:
        if not isinstance(item, str):
            continue
        item = item.strip()
        
        if '嵌入式' in item or '天花板嵌入式' in item:
            return '嵌入式安装'
        elif '吸顶式' in item:
            return '吸顶式安装'
        elif '悬挂' in item or '吊装' in item:
            return '吊装式安装'
        elif '轨道' in item:
            return '轨道式安装'
        elif '壁挂' in item:
            return '壁挂式安装'
    return ""

def extract_light_source(ocr_list: List[str]) -> str:
    """提取光源种类"""
    for i, item in enumerate(ocr_list):
        if not isinstance(item, str):
            continue
        item = item.strip()
        
        if item == '光源种类' and i + 1 < len(ocr_list):
            next_item = ocr_list[i + 1]
            if isinstance(next_item, str):
                return next_item.strip()
        
        if item == 'LED':
            return 'LED'
    return ""

def extract_lifespan(ocr_list: List[str]) -> str:
    """提取使用寿命"""
    for item in ocr_list:
        if not isinstance(item, str):
            continue
        item = item.strip()
        
        if '使用寿命' in item or '寿命' in item:
            match = re.search(r'([\d.]+)\s*小时', item)
            if match:
                return match.group(1)
    return ""

def find_ocr_file(file_id: str) -> Optional[str]:
    """根据文件ID查找对应的OCR txt文件"""
    possible_names = [file_id, f"-{file_id}", f"_{file_id}"]
    
    for name in possible_names:
        folder_path = os.path.join(PADDLEOCR_OUTPUT_DIR, name)
        if os.path.isdir(folder_path):
            for f in os.listdir(folder_path):
                if f.endswith('.txt'):
                    return os.path.join(folder_path, f)
    return None

def parse_product_data(file_id: str) -> Optional[Tuple[Dict, Dict]]:
    """解析单个产品的完整数据"""
    txt_path = find_ocr_file(file_id)
    
    if not txt_path or not os.path.exists(txt_path):
        return None
    
    with open(txt_path, 'r', encoding='utf-8') as f:
        txt_content = f.read()
    
    ocr_list = parse_ocr_list(txt_content)
    if not ocr_list:
        return None
    
    brand, brand_idx = extract_brand(ocr_list)
    model = extract_model(ocr_list)
    product_number = extract_product_number(ocr_list)
    
    power = extract_power(ocr_list)
    flux = extract_flux(ocr_list)
    cct = extract_cct(ocr_list)
    cri = extract_cri(ocr_list)
    efficiency = extract_efficiency(ocr_list)
    lor = extract_lor(ocr_list)
    ip_rating = extract_ip_rating(ocr_list)
    dimensions = extract_dimensions(ocr_list)
    installation = extract_installation(ocr_list)
    light_source = extract_light_source(ocr_list)
    lifespan = extract_lifespan(ocr_list)
    
    light_product = {
        "产品基础信息": {
            "产品型号": model,
            "产品编号": product_number,
            "品牌": brand,
            "创建信息": "",
            "说明": ""
        },
        "物理特性": {
            "外壳材质": "",
            "安装方式": installation,
            "形状与尺寸(毫米)": dimensions,
            "可调性": ""
        },
        "光学特性": {
            "光源种类": light_source,
            "额定光源功率(瓦)": power,
            "总光通量(流明)": flux,
            "光效(流明/瓦)": efficiency,
            "色温(K)": cct,
            "显色指数(RA)": cri,
            "光输出比(%)": lor,
            "SDIM值": "",
            "统一眩光值(UGR)": "",
            "系统功率(瓦)": power
        },
        "电气特性": {},
        "防护与寿命": {
            "防护等级(IP)": ip_rating,
            "使用寿命(小时)": lifespan
        }
    }
    
    summary_item = {
        "产品ID": 0,
        "产品型号": model,
        "产品编号": product_number,
        "品牌": brand,
        "源文件路径": f"{file_id}\\auto\\{file_id}.json",
        "文件夹名称": file_id,
        "JSON文件": f"{file_id}.json",
        "结构化参数": {
            "功率_W": power,
            "光通量_lm": flux,
            "色温_K": cct,
            "显色指数_Ra": cri,
            "光效_lmW": efficiency,
            "防护等级_IP": ip_rating,
            "光源种类": light_source,
            "安装方式": installation
        }
    }
    
    return light_product, summary_item

def main():
    print("=" * 60)
    print("从 paddleOCR_output 直接解析产品数据（改进版）")
    print("=" * 60)
    
    existing_summary_path = os.path.join(PRODUCTS_EXPORT_DIR, "products_summary.json")
    existing_products = []
    if os.path.exists(existing_summary_path):
        with open(existing_summary_path, 'r', encoding='utf-8') as f:
            existing_data = json.load(f)
        existing_products = existing_data.get("产品列表", [])
        print(f"已存在 {len(existing_products)} 个产品")
    
    product_id_map = {}
    for p in existing_products:
        folder_name = p.get("文件夹名称", "")
        if folder_name:
            product_id_map[folder_name] = p.get("产品ID", 0)
    
    all_folders = set()
    if os.path.exists(PADDLEOCR_OUTPUT_DIR):
        for folder in os.listdir(PADDLEOCR_OUTPUT_DIR):
            folder_path = os.path.join(PADDLEOCR_OUTPUT_DIR, folder)
            if os.path.isdir(folder_path):
                clean_name = folder.lstrip('-_')
                all_folders.add(clean_name)
    
    print(f"找到 {len(all_folders)} 个产品文件夹")
    
    next_id = max(product_id_map.values()) if product_id_map else 0
    for folder_name in sorted(all_folders):
        if folder_name not in product_id_map:
            next_id += 1
            product_id_map[folder_name] = next_id
    
    updated_products = []
    updated_count = 0
    error_count = 0
    
    for i, folder_name in enumerate(sorted(all_folders)):
        product_id = product_id_map.get(folder_name, 0)
        
        if (i + 1) % 500 == 0:
            print(f"处理进度: {i+1}/{len(all_folders)}")
        
        try:
            result = parse_product_data(folder_name)
            if result:
                light_product, summary_item = result
                summary_item["产品ID"] = product_id
                
                json_path = os.path.join(LIGHT_PRODUCTS_DIR, f"{folder_name}.json")
                with open(json_path, 'w', encoding='utf-8') as f:
                    json.dump(light_product, f, ensure_ascii=False, indent=4)
                
                updated_products.append(summary_item)
                updated_count += 1
            else:
                error_count += 1
        except Exception as e:
            print(f"处理失败 {folder_name}: {e}")
            error_count += 1
    
    updated_products.sort(key=lambda x: x["产品ID"])
    
    summary_data = {
        "导出时间": datetime.now().isoformat(),
        "总产品数": len(updated_products),
        "产品列表": updated_products
    }
    
    summary_path = os.path.join(PRODUCTS_EXPORT_DIR, "products_summary.json")
    with open(summary_path, 'w', encoding='utf-8') as f:
        json.dump(summary_data, f, ensure_ascii=False, indent=4)
    
    frontend_path = os.path.join(FRONTEND_DATA_DIR, "products_summary.json")
    with open(frontend_path, 'w', encoding='utf-8') as f:
        json.dump(summary_data, f, ensure_ascii=False, indent=4)
    
    brands_found = set()
    for p in updated_products:
        if p.get("品牌"):
            brands_found.add(p["品牌"])
    
    print("\n" + "=" * 60)
    print("解析完成!")
    print(f"总产品数: {len(updated_products)}")
    print(f"已更新: {updated_count}")
    print(f"处理失败: {error_count}")
    print(f"发现品牌: {len(brands_found)} 个")
    print(f"品牌列表: {sorted(brands_found)}")
    print("=" * 60)

if __name__ == "__main__":
    main()
