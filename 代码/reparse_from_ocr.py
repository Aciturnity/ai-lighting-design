# -*- coding: utf-8 -*-
"""
从 paddleOCR_output 直接解析产品数据
生成完整的 products_summary.json 和 light_products JSON文件
包含结构化参数，无需从型号字符串猜测
"""
import os
import json
import re
import ast
import shutil
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple

BASE_DIR = r"c:\Users\lml\Desktop\项目汇总\AI内容生成平台\ai_note_generate-master (1)\ai_note_generate-master"
PADDLEOCR_OUTPUT_DIR = os.path.join(BASE_DIR, "paddleOCR_output")
LIGHT_PRODUCTS_DIR = os.path.join(BASE_DIR, "light_products")
PRODUCTS_EXPORT_DIR = os.path.join(BASE_DIR, "products_export")
FRONTEND_DATA_DIR = os.path.join(BASE_DIR, "frontend", "public", "data")

KNOWN_BRANDS = [
    'OPPLE', '飞利浦', 'PHILIPS', '欧司朗', 'OSRAM', '雷士', 'NVC', '三安', 'SANAN',
    '佛山照明', 'FSL', '阳光照明', 'YANKON', '欧普', 'OPPLE LIGHTING', '松下', 'PANASONIC',
    'GE', '通用电气', '科锐', 'CREE', '西铁城', 'CITIZEN', '首尔半导体', 'SEOUL SEMICONDUCTOR',
    '日亚', 'NICHIA', '夏普', 'SHARP', '东芝', 'TOSHIBA', '三星', 'SAMSUNG', 'LG',
    '木林森', 'MLS', '鸿利智汇', 'HONGLI', '国星光电', 'NATIONSTAR', '兆驰股份', 'HC SEMITEK',
    'TCL', '美的', 'MIDEA', '海尔', 'HAIER', '格力', 'GREE', '小米', 'XIAOMI',
    'YEELIGHT', '得邦照明', 'TBEA', '立达信', 'LEEDARSON', '阳光', 'YANGGUANG',
    '三雄极光', 'PAK', '祺雅照明', 'QIYA', '华艺照明', 'HUAYI', '新特丽', 'SUNLIGHT',
    '皓工', 'HAOGONG', '欧普照明'
]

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

def parse_md_content(content: str) -> Dict[str, str]:
    """解析MD文件内容，提取关键信息"""
    result = {}
    lines = content.split('\n')
    current_section = None
    
    for line in lines:
        line = line.strip()
        if not line or line.startswith('<div') or line.startswith('<img'):
            continue
        
        if line.startswith('## '):
            current_section = line[3:].strip()
            continue
        
        if '：' in line:
            parts = line.split('：', 1)
            if len(parts) == 2:
                key = parts[0].strip()
                value = parts[1].strip()
                result[key] = value
    
    return result

def find_brand_in_list(ocr_list: List[str]) -> Tuple[str, int]:
    """从OCR列表中找到品牌"""
    for i, item in enumerate(ocr_list):
        if not isinstance(item, str):
            continue
        item_upper = item.upper().strip()
        for brand in KNOWN_BRANDS:
            if brand.upper() == item_upper:
                return item.strip(), i
            if brand.upper() in item_upper and len(brand) >= 3:
                if item_upper.startswith(brand.upper()) or item_upper.endswith(brand.upper()):
                    return brand, i
    return "", -1

def extract_product_number(ocr_list: List[str]) -> str:
    """从OCR列表中提取产品编号"""
    for item in ocr_list:
        if isinstance(item, str):
            item = item.strip()
            if item.isdigit() and len(item) >= 6:
                return item
            match = re.match(r'^(\d{6,})$', item)
            if match:
                return match.group(1)
    return ""

def extract_model_from_list(ocr_list: List[str]) -> str:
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
        
        if '功率' in item and '瓦' in item:
            match = re.search(r'([\d.]+)\s*瓦', item)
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
                match = re.search(r'([\d.]+)\s*lm?', next_item, re.IGNORECASE)
                if match:
                    return match.group(1)
        
        if '流明' in item or 'lm' in item.lower():
            match = re.search(r'([\d.]+)\s*(?:lm|流明)?', item, re.IGNORECASE)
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
        
        if '色温' in item:
            match = re.search(r'(\d{3,4})\s*K', item)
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
        
        if 'RA' in item.upper() or '显色' in item:
            match = re.search(r'RA?(\d{2})', item, re.IGNORECASE)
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
        
        if '光效' in item:
            match = re.search(r'([\d.]+)\s*lm/W', item, re.IGNORECASE)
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
    for item in ocr_list:
        if not isinstance(item, str):
            continue
        item = item.strip()
        
        if item == 'IP':
            continue
        
        if 'IP:' in item.upper():
            match = re.search(r'IP[:\s]*(\d+)', item, re.IGNORECASE)
            if match:
                return f"IP{match.group(1)}"
        
        match = re.search(r'IP\s*(\d{2})', item, re.IGNORECASE)
        if match:
            return f"IP{match.group(1)}"
    
    return ""

def extract_dimensions(ocr_list: List[str]) -> Dict[str, str]:
    """提取尺寸"""
    dimensions = {"长度": "", "宽度": "", "高度": ""}
    
    for i, item in enumerate(ocr_list):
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
        
        if '安装方式' in item:
            if '嵌入式' in item:
                return '嵌入式安装'
            elif '吸顶式' in item:
                return '吸顶式安装'
            elif '悬挂' in item or '吊装' in item:
                return '吊装式安装'
            elif '轨道' in item:
                return '轨道式安装'
            elif '壁挂' in item:
                return '壁挂式安装'
        
        if '嵌入式' in item:
            return '嵌入式安装'
        elif '吸顶式' in item:
            return '吸顶式安装'
        elif '天花板嵌入式' in item:
            return '嵌入式安装'
    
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
        elif 'LED' in item.upper():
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

def find_ocr_files(file_id: str) -> Tuple[Optional[str], Optional[str]]:
    """根据文件ID查找对应的OCR文件"""
    possible_names = [file_id, f"-{file_id}", f"_{file_id}"]
    
    for name in possible_names:
        folder_path = os.path.join(PADDLEOCR_OUTPUT_DIR, name)
        if os.path.isdir(folder_path):
            txt_file = None
            md_file = None
            
            for f in os.listdir(folder_path):
                if f.endswith('.txt'):
                    txt_file = os.path.join(folder_path, f)
                elif f.endswith('.md'):
                    md_file = os.path.join(folder_path, f)
            
            return txt_file, md_file
    
    return None, None

def parse_product_data(file_id: str) -> Dict[str, Any]:
    """解析单个产品的完整数据"""
    txt_path, md_path = find_ocr_files(file_id)
    
    ocr_list = []
    md_content = ""
    
    if txt_path and os.path.exists(txt_path):
        with open(txt_path, 'r', encoding='utf-8') as f:
            txt_content = f.read()
        ocr_list = parse_ocr_list(txt_content) or []
    
    if md_path and os.path.exists(md_path):
        with open(md_path, 'r', encoding='utf-8') as f:
            md_content = f.read()
    
    if not ocr_list:
        return None
    
    brand, brand_idx = find_brand_in_list(ocr_list)
    model = extract_model_from_list(ocr_list)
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
    print("从 paddleOCR_output 直接解析产品数据")
    print("=" * 60)
    
    existing_summary_path = os.path.join(PRODUCTS_EXPORT_DIR, "products_summary.json")
    if os.path.exists(existing_summary_path):
        with open(existing_summary_path, 'r', encoding='utf-8') as f:
            existing_data = json.load(f)
        existing_products = existing_data.get("产品列表", [])
        print(f"已存在 {len(existing_products)} 个产品")
    else:
        existing_products = []
        print("未找到现有数据文件")
    
    product_id_map = {}
    for p in existing_products:
        folder_name = p.get("文件夹名称", "")
        if folder_name:
            product_id_map[folder_name] = p.get("产品ID", 0)
    
    updated_products = []
    updated_count = 0
    error_count = 0
    
    all_folders = set()
    if os.path.exists(PADDLEOCR_OUTPUT_DIR):
        for folder in os.listdir(PADDLEOCR_OUTPUT_DIR):
            folder_path = os.path.join(PADDLEOCR_OUTPUT_DIR, folder)
            if os.path.isdir(folder_path):
                all_folders.add(folder.lstrip('-_'))
    
    print(f"找到 {len(all_folders)} 个产品文件夹")
    
    next_id = max(product_id_map.values()) if product_id_map else 0
    
    for folder_name in sorted(all_folders):
        if folder_name not in product_id_map:
            next_id += 1
            product_id_map[folder_name] = next_id
    
    for folder_name in sorted(all_folders):
        product_id = product_id_map.get(folder_name, 0)
        
        if (product_id) % 500 == 0:
            print(f"处理进度: 产品ID {product_id}")
        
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
    print(f"已保存: {summary_path}")
    
    frontend_path = os.path.join(FRONTEND_DATA_DIR, "products_summary.json")
    with open(frontend_path, 'w', encoding='utf-8') as f:
        json.dump(summary_data, f, ensure_ascii=False, indent=4)
    print(f"已保存: {frontend_path}")
    
    print("\n" + "=" * 60)
    print("解析完成!")
    print(f"总产品数: {len(updated_products)}")
    print(f"已更新: {updated_count}")
    print(f"处理失败: {error_count}")
    print("=" * 60)

if __name__ == "__main__":
    print("开始执行...")
    print(f"PADDLEOCR_OUTPUT_DIR: {PADDLEOCR_OUTPUT_DIR}")
    print(f"目录存在: {os.path.exists(PADDLEOCR_OUTPUT_DIR)}")
    main()
    print("执行完成!")
