# -*- coding: utf-8 -*-
"""
调试AIRAM品牌识别问题
"""
import os
import re
import ast
from typing import List, Optional, Tuple

BASE_DIR = r"c:\Users\lml\Desktop\项目汇总\AI内容生成平台\ai_note_generate-master (1)\ai_note_generate-master"
PADDLEOCR_OUTPUT_DIR = os.path.join(BASE_DIR, "paddleOCR_output")

def parse_ocr_list(content: str) -> Optional[List[str]]:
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
    print(f"  extract_brand called, list length: {len(ocr_list)}")
    
    if len(ocr_list) > 3:
        candidate = ocr_list[3]
        print(f"  索引3的元素: '{candidate}'")
        print(f"  is_brand结果: {is_brand(candidate, ocr_list, 3)}")
        
        if is_brand(candidate, ocr_list, 3):
            brand = candidate.strip()
            print(f"  识别的品牌: '{brand}'")
            return brand, 3
    
    return "", -1

folder_name = "cwzgcXGQ2qGrxqBZvoMTA"
folder_path = os.path.join(PADDLEOCR_OUTPUT_DIR, f"_{folder_name}")
txt_path = os.path.join(folder_path, f"_{folder_name}.txt")

print(f"TXT路径: {txt_path}")
print(f"文件存在: {os.path.exists(txt_path)}")

with open(txt_path, 'r', encoding='utf-8') as f:
    content = f.read()

ocr_list = parse_ocr_list(content)
print(f"\nOCR列表前10个元素:")
for i, item in enumerate(ocr_list[:10]):
    print(f"  索引{i}: '{item}'")

print(f"\n提取品牌:")
brand, idx = extract_brand(ocr_list)
print(f"\n最终结果: 品牌='{brand}', 索引={idx}")
