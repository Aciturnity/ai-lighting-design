# -*- coding: utf-8 -*-
"""
批量修复 light_products 目录中的错误JSON文件
从 paddleOCR_output 原始数据中正确提取品牌和型号信息
"""
import os
import json
import re
import ast
import logging
from typing import Dict, Any, Optional, List, Tuple

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('fix_light_products.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIGHT_PRODUCTS_DIR = os.path.join(BASE_DIR, 'light_products')
PADDLEOCR_OUTPUT_DIR = os.path.join(BASE_DIR, 'paddleOCR_output')

KNOWN_BRANDS = [
    'OPPLE', '飞利浦', 'PHILIPS', '欧司朗', 'OSRAM', '雷士', 'NVC', '三安', 'SANAN',
    '佛山照明', 'FSL', '阳光照明', 'YANKON', '欧普', 'OPPLE LIGHTING', '松下', 'PANASONIC',
    'GE', '通用电气', '科锐', 'CREE', '西铁城', 'CITIZEN', '首尔半导体', 'SEOUL SEMICONDUCTOR',
    '日亚', 'NICHIA', '夏普', 'SHARP', '东芝', 'TOSHIBA', '三星', 'SAMSUNG', 'LG',
    '木林森', 'MLS', '鸿利智汇', 'HONGLI', '国星光电', 'NATIONSTAR', '兆驰股份', 'HC SEMITEK',
    '艾笛森', 'EDISON', '光宝科技', 'LITE-ON', '亿光', 'EVERLIGHT', '宏齐科技', 'HARVATEK',
    '今台电子', 'KINGBRIGHT', '光磊科技', 'OPTO TECH', '佰鸿工业', 'BRIGHT LED',
    'TCL', '美的', 'MIDEA', '海尔', 'HAIER', '格力', 'GREE', '小米', 'XIAOMI',
    'YEELIGHT', '得邦照明', 'TBEA', '立达信', 'LEEDARSON', '阳光', 'YANGGUANG',
    '三雄极光', 'PAK', '祺雅照明', 'QIYA', '华艺照明', 'HUAYI', '新特丽', 'SUNLIGHT',
    '琪朗灯饰', 'QILANG', '开元灯饰', 'KAIYUAN', '宝辉灯饰', 'BAOHUI', '文行灯饰', 'WX',
    '东方灯饰', 'DONGFANG', '华泰照明', 'HUATAI', '胜球灯饰', 'SHENGQIU',
    '奥朵', 'AOZZO', '伦灯灯饰', 'LUNDENG', '灯屋', 'DENGWU', '品信灯饰', 'PINXIN',
    '世源', 'SHIYUAN', '岚珊', 'LANSHAN', '蒙特丽', 'MONTELI', '凯乔', 'KAIQIAO',
    '可洛', 'KELUO', '吉豪', 'JIHAO', '钜豪', 'JUHAO', '帝歌', 'DIGE', '澳克士', 'AOKESHI',
    '华艺', 'HUAYI', '宝辉', 'BAOHUI', '开元', 'KAIYUAN', '琪朗', 'QILANG', '胜球', 'SHENGQIU',
    '文行', 'WENXING', '东方', 'DONGFANG', '华泰', 'HUATAI', '新特丽', 'XINTELI',
    '亮A', 'LIANGA', '华裕', 'HUAYU', '钱旺', 'QIANWANG', '宝迪', 'BAODI', '澳克士', 'AOKESHI',
    '亮族', 'LIANGZU', '华强', 'HUAQIANG', '华辉', 'HUAHUI', '华艺', 'HUAYI',
    '皓工', 'HAOGONG', '欧普照明', 'OPPLE LIGHTING'
]

def parse_ocr_list(content: str) -> Optional[List[str]]:
    """解析OCR文件中的Python列表格式"""
    content = content.strip()
    try:
        if content.startswith('[') and content.endswith(']'):
            data = ast.literal_eval(content)
            if isinstance(data, list):
                return data
    except Exception as e:
        logging.debug(f"解析列表失败: {e}")
    return None

def find_brand_in_list(ocr_list: List[str]) -> Tuple[str, int]:
    """
    从OCR列表中找到品牌
    返回 (品牌名, 品牌在列表中的索引)
    """
    for i, item in enumerate(ocr_list):
        if not isinstance(item, str):
            continue
        item_upper = item.upper().strip()
        for brand in KNOWN_BRANDS:
            if brand.upper() == item_upper or item_upper == brand.upper():
                return item.strip(), i
            if brand.upper() in item_upper and len(brand) >= 3:
                if item_upper.startswith(brand.upper()) or item_upper.endswith(brand.upper()):
                    return brand, i
    return "", -1

def extract_product_number(ocr_list: List[str]) -> str:
    """从OCR列表中提取产品编号（纯数字字符串）"""
    for item in ocr_list:
        if isinstance(item, str):
            item = item.strip()
            if item.isdigit() and len(item) >= 6:
                return item
    return ""

def extract_model_from_list(ocr_list: List[str]) -> str:
    """
    从OCR列表中提取产品型号
    通常是索引1的元素（第二个元素）
    """
    if len(ocr_list) > 1:
        model = ocr_list[1]
        if isinstance(model, str) and len(model.strip()) > 3:
            return model.strip()
    return ""

def extract_dimensions(ocr_list: List[str]) -> Dict[str, str]:
    """从OCR列表中提取尺寸信息"""
    dimensions = {"长度": "", "宽度": "", "高度": ""}
    
    for i, item in enumerate(ocr_list):
        if not isinstance(item, str):
            continue
        item = item.strip()
        if '长' in item and '毫米' in item:
            match = re.search(r'(\d+)', item)
            if match:
                dimensions['长度'] = match.group(1)
        elif '宽' in item and '毫米' in item:
            match = re.search(r'(\d+)', item)
            if match:
                dimensions['宽度'] = match.group(1)
        elif '高' in item and '毫米' in item:
            match = re.search(r'(\d+)', item)
            if match:
                dimensions['高度'] = match.group(1)
    
    return dimensions

def extract_power_info(ocr_list: List[str]) -> Dict[str, str]:
    """从OCR列表中提取功率信息"""
    power_info = {
        "额定光源功率(瓦)": "",
        "系统功率(瓦)": ""
    }
    
    for i, item in enumerate(ocr_list):
        if not isinstance(item, str):
            continue
        item = item.strip()
        
        if item == '额定光源功率' and i + 1 < len(ocr_list):
            next_item = ocr_list[i + 1]
            if isinstance(next_item, str):
                match = re.search(r'([\d.]+)', next_item)
                if match:
                    power_info['额定光源功率(瓦)'] = match.group(1)
        
        if '功率' in item and '瓦' in item:
            match = re.search(r'([\d.]+)\s*瓦', item)
            if match:
                if not power_info['额定光源功率(瓦)']:
                    power_info['额定光源功率(瓦)'] = match.group(1)
        
        if '系统功率' in item:
            match = re.search(r'([\d.]+)', item)
            if match:
                power_info['系统功率(瓦)'] = match.group(1)
    
    return power_info

def extract_optical_info(ocr_list: List[str]) -> Dict[str, str]:
    """从OCR列表中提取光学特性信息"""
    optical_info = {
        "光源种类": "",
        "总光通量(流明)": "",
        "光效(流明/瓦)": "",
        "色温(K)": "",
        "显色指数(RA)": "",
        "光输出比(%)": ""
    }
    
    for i, item in enumerate(ocr_list):
        if not isinstance(item, str):
            continue
        item = item.strip()
        
        if item == '光源种类' and i + 1 < len(ocr_list):
            next_item = ocr_list[i + 1]
            if isinstance(next_item, str):
                optical_info['光源种类'] = next_item.strip()
        
        if item == '总光通量' and i + 1 < len(ocr_list):
            next_item = ocr_list[i + 1]
            if isinstance(next_item, str):
                match = re.search(r'([\d.]+)', next_item)
                if match:
                    optical_info['总光通量(流明)'] = match.group(1)
        
        if item == '光效' and i + 1 < len(ocr_list):
            next_item = ocr_list[i + 1]
            if isinstance(next_item, str):
                match = re.search(r'([\d.]+)', next_item)
                if match:
                    optical_info['光效(流明/瓦)'] = match.group(1)
        
        if item == 'CCT' and i + 1 < len(ocr_list):
            next_item = ocr_list[i + 1]
            if isinstance(next_item, str):
                match = re.search(r'([\d.]+)', next_item)
                if match:
                    optical_info['色温(K)'] = match.group(1)
        
        if item == 'CRI' and i + 1 < len(ocr_list):
            next_item = ocr_list[i + 1]
            if isinstance(next_item, str):
                match = re.search(r'([\d.]+)', next_item)
                if match:
                    optical_info['显色指数(RA)'] = match.group(1)
        
        if item == 'LOR' and i + 1 < len(ocr_list):
            next_item = ocr_list[i + 1]
            if isinstance(next_item, str):
                match = re.search(r'([\d.]+)', next_item)
                if match:
                    optical_info['光输出比(%)'] = match.group(1)
    
    for item in ocr_list:
        if not isinstance(item, str):
            continue
        item_stripped = item.strip()
        
        if '色温' in item_stripped and 'K' in item_stripped:
            match = re.search(r'(\d+)\s*K', item_stripped)
            if match and not optical_info['色温(K)']:
                optical_info['色温(K)'] = match.group(1)
        
        if '显色' in item_stripped or 'RA' in item_stripped.upper():
            match = re.search(r'RA?(\d+)', item_stripped, re.IGNORECASE)
            if match and not optical_info['显色指数(RA)']:
                optical_info['显色指数(RA)'] = match.group(1)
        
        if '流明' in item_stripped and 'lm' in item_stripped.lower():
            match = re.search(r'([\d.]+)\s*lm', item_stripped, re.IGNORECASE)
            if match and not optical_info['总光通量(流明)']:
                optical_info['总光通量(流明)'] = match.group(1)
    
    return optical_info

def extract_install_method(ocr_list: List[str]) -> str:
    """从OCR列表中提取安装方式"""
    install_methods = []
    
    for item in ocr_list:
        if not isinstance(item, str):
            continue
        item = item.strip()
        
        if '安装方式' in item:
            match = re.search(r'安装方式[：:]\s*(.+)', item)
            if match:
                install_methods.append(match.group(1).strip())
        
        if '嵌入式' in item:
            install_methods.append('嵌入式安装')
        elif '吸顶式' in item:
            install_methods.append('吸顶式安装')
        elif '吊装' in item or '悬挂' in item:
            install_methods.append('吊装式安装')
        elif '壁挂' in item:
            install_methods.append('壁挂式安装')
        elif '轨道' in item:
            install_methods.append('轨道式安装')
    
    if install_methods:
        return install_methods[0]
    return ""

def extract_protection_info(ocr_list: List[str]) -> Dict[str, str]:
    """从OCR列表中提取防护信息"""
    protection_info = {
        "防护等级(IP)": "",
        "使用寿命(小时)": ""
    }
    
    for item in ocr_list:
        if not isinstance(item, str):
            continue
        item = item.strip()
        
        if 'IP' in item.upper():
            match = re.search(r'IP\s*(\d+)', item, re.IGNORECASE)
            if match:
                protection_info['防护等级(IP)'] = f"IP{match.group(1)}"
        
        if '使用寿命' in item or '寿命' in item:
            match = re.search(r'([\d.]+)\s*小时', item)
            if match:
                protection_info['使用寿命(小时)'] = match.group(1)
    
    return protection_info

def find_ocr_file(file_id: str) -> Optional[str]:
    """
    根据文件ID查找对应的OCR文件
    paddleOCR_output目录中的文件夹名可能有前缀 - 或 _
    """
    possible_names = [
        file_id,
        f"-{file_id}",
        f"_{file_id}",
        f"{file_id}",
    ]
    
    for name in possible_names:
        folder_path = os.path.join(PADDLEOCR_OUTPUT_DIR, name)
        if os.path.isdir(folder_path):
            txt_file = os.path.join(folder_path, f"{name}.txt")
            if os.path.exists(txt_file):
                return txt_file
            
            for f in os.listdir(folder_path):
                if f.endswith('.txt'):
                    return os.path.join(folder_path, f)
    
    return None

def fix_json_file(json_path: str, ocr_path: str) -> bool:
    """
    根据OCR数据修复JSON文件
    返回是否进行了修复
    """
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            json_data = json.load(f)
        
        with open(ocr_path, 'r', encoding='utf-8') as f:
            ocr_content = f.read()
        
        ocr_list = parse_ocr_list(ocr_content)
        if not ocr_list:
            logging.warning(f"无法解析OCR文件: {ocr_path}")
            return False
        
        fixed = False
        
        correct_model = extract_model_from_list(ocr_list)
        correct_brand, brand_idx = find_brand_in_list(ocr_list)
        correct_number = extract_product_number(ocr_list)
        
        if '产品基础信息' not in json_data:
            json_data['产品基础信息'] = {}
        
        current_model = json_data['产品基础信息'].get('产品型号', '')
        current_brand = json_data['产品基础信息'].get('品牌', '')
        current_number = json_data['产品基础信息'].get('产品编号', '')
        
        if correct_model and correct_model != current_model:
            if len(correct_model) > len(current_model) or current_model in correct_model:
                json_data['产品基础信息']['产品型号'] = correct_model
                logging.info(f"  修复型号: '{current_model}' -> '{correct_model}'")
                fixed = True
        
        if correct_brand and correct_brand != current_brand:
            if correct_brand.upper() not in current_model.upper():
                json_data['产品基础信息']['品牌'] = correct_brand
                logging.info(f"  修复品牌: '{current_brand}' -> '{correct_brand}'")
                fixed = True
        
        if correct_number and correct_number != current_number:
            json_data['产品基础信息']['产品编号'] = correct_number
            logging.info(f"  修复编号: '{current_number}' -> '{correct_number}'")
            fixed = True
        
        dimensions = extract_dimensions(ocr_list)
        if '物理特性' not in json_data:
            json_data['物理特性'] = {'形状与尺寸(毫米)': {}}
        if '形状与尺寸(毫米)' not in json_data['物理特性']:
            json_data['物理特性']['形状与尺寸(毫米)'] = {}
        
        for dim_key, dim_value in dimensions.items():
            if dim_value:
                current_dim = json_data['物理特性']['形状与尺寸(毫米)'].get(dim_key, '')
                if dim_value != current_dim:
                    json_data['物理特性']['形状与尺寸(毫米)'][dim_key] = dim_value
                    logging.info(f"  修复尺寸{dim_key}: '{current_dim}' -> '{dim_value}'")
                    fixed = True
        
        power_info = extract_power_info(ocr_list)
        if '光学特性' not in json_data:
            json_data['光学特性'] = {}
        
        for power_key, power_value in power_info.items():
            if power_value:
                current_power = json_data['光学特性'].get(power_key, '')
                if power_value != current_power and current_power in ['', '3.及']:
                    json_data['光学特性'][power_key] = power_value
                    logging.info(f"  修复{power_key}: '{current_power}' -> '{power_value}'")
                    fixed = True
        
        optical_info = extract_optical_info(ocr_list)
        for opt_key, opt_value in optical_info.items():
            if opt_value:
                current_opt = json_data['光学特性'].get(opt_key, '')
                if opt_value != current_opt and not current_opt:
                    json_data['光学特性'][opt_key] = opt_value
                    logging.info(f"  修复{opt_key}: '{current_opt}' -> '{opt_value}'")
                    fixed = True
        
        install_method = extract_install_method(ocr_list)
        if install_method:
            if '物理特性' not in json_data:
                json_data['物理特性'] = {}
            current_install = json_data['物理特性'].get('安装方式', '')
            if install_method != current_install and not current_install:
                json_data['物理特性']['安装方式'] = install_method
                logging.info(f"  修复安装方式: '{current_install}' -> '{install_method}'")
                fixed = True
        
        protection_info = extract_protection_info(ocr_list)
        if '防护与寿命' not in json_data:
            json_data['防护与寿命'] = {}
        
        for prot_key, prot_value in protection_info.items():
            if prot_value:
                current_prot = json_data['防护与寿命'].get(prot_key, '')
                if prot_value != current_prot and not current_prot:
                    json_data['防护与寿命'][prot_key] = prot_value
                    logging.info(f"  修复{prot_key}: '{current_prot}' -> '{prot_value}'")
                    fixed = True
        
        if fixed:
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(json_data, f, indent=4, ensure_ascii=False)
        
        return fixed
        
    except Exception as e:
        logging.error(f"处理文件失败 {json_path}: {e}")
        return False

def main():
    logging.info("=" * 60)
    logging.info("开始批量修复 light_products 目录中的JSON文件")
    logging.info("=" * 60)
    
    if not os.path.exists(LIGHT_PRODUCTS_DIR):
        logging.error(f"light_products 目录不存在: {LIGHT_PRODUCTS_DIR}")
        return
    
    if not os.path.exists(PADDLEOCR_OUTPUT_DIR):
        logging.error(f"paddleOCR_output 目录不存在: {PADDLEOCR_OUTPUT_DIR}")
        return
    
    json_files = [f for f in os.listdir(LIGHT_PRODUCTS_DIR) if f.endswith('.json')]
    total_files = len(json_files)
    logging.info(f"找到 {total_files} 个JSON文件")
    
    fixed_count = 0
    not_found_count = 0
    error_count = 0
    
    for i, json_file in enumerate(json_files):
        file_id = json_file.replace('.json', '')
        
        if (i + 1) % 100 == 0 or i == 0:
            logging.info(f"\n处理进度: {i+1}/{total_files}")
        
        json_path = os.path.join(LIGHT_PRODUCTS_DIR, json_file)
        ocr_path = find_ocr_file(file_id)
        
        if not ocr_path:
            not_found_count += 1
            logging.debug(f"未找到对应的OCR文件: {file_id}")
            continue
        
        try:
            if fix_json_file(json_path, ocr_path):
                fixed_count += 1
        except Exception as e:
            error_count += 1
            logging.error(f"处理失败: {json_file} - {e}")
    
    logging.info("\n" + "=" * 60)
    logging.info("修复完成!")
    logging.info(f"总文件数: {total_files}")
    logging.info(f"已修复: {fixed_count}")
    logging.info(f"未找到OCR文件: {not_found_count}")
    logging.info(f"处理失败: {error_count}")
    logging.info("=" * 60)

if __name__ == "__main__":
    main()
