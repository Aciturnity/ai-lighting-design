# -*- coding: utf-8 -*-
"""
调试脚本 - 检查OCR数据提取
"""
import os
import re
import ast
from typing import List, Optional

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

def find_ocr_file(file_id: str) -> Optional[str]:
    possible_names = [file_id, f"-{file_id}", f"_{file_id}"]
    for name in possible_names:
        folder_path = os.path.join(PADDLEOCR_OUTPUT_DIR, name)
        if os.path.isdir(folder_path):
            for f in os.listdir(folder_path):
                if f.endswith('.txt'):
                    return os.path.join(folder_path, f)
    return None

def extract_flux_debug(ocr_list: List[str]) -> str:
    """提取光通量 - 带调试"""
    print(f"\n=== 提取光通量 ===")
    
    for i, item in enumerate(ocr_list):
        if not isinstance(item, str):
            continue
        item = item.strip()
        
        print(f"索引 {i}: '{item}'")
        
        if item == '总光通量':
            print(f"  -> 找到 '总光通量' 在索引 {i}")
            if i + 1 < len(ocr_list):
                next_item = ocr_list[i + 1]
                print(f"  -> 下一个元素: '{next_item}'")
                match = re.search(r'([\d.]+)\s*lm', next_item, re.IGNORECASE)
                if match:
                    result = match.group(1)
                    print(f"  -> 提取到: {result}")
                    return result
    
    for item in ocr_list:
        if not isinstance(item, str):
            continue
        item = item.strip()
        
        if '总输出流明' in item:
            print(f"  -> 找到包含 '总输出流明' 的元素: '{item}'")
            match = re.search(r'总输出流明[：:]\s*([\d.]+)\s*lm', item, re.IGNORECASE)
            if match:
                result = match.group(1)
                print(f"  -> 提取到: {result}")
                return result
    
    return ""

file_id = "1hrnFTPQSChrH1LpAbofg"
txt_path = find_ocr_file(file_id)

if txt_path:
    print(f"找到OCR文件: {txt_path}")
    with open(txt_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    ocr_list = parse_ocr_list(content)
    if ocr_list:
        print(f"\nOCR列表长度: {len(ocr_list)}")
        
        flux = extract_flux_debug(ocr_list)
        print(f"\n最终提取的光通量: {flux}")
else:
    print(f"未找到OCR文件: {file_id}")
