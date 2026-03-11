# -*- coding: utf-8 -*-
import os
import re
import ast

BASE_DIR = r"c:\Users\lml\Desktop\项目汇总\AI内容生成平台\ai_note_generate-master (1)\ai_note_generate-master"
PADDLEOCR_OUTPUT_DIR = os.path.join(BASE_DIR, "paddleOCR_output")

folder_name = "cwzgcXGQ2qGrxqBZvoMTA"
folder_path = os.path.join(PADDLEOCR_OUTPUT_DIR, f"_{folder_name}")
txt_path = os.path.join(folder_path, f"_{folder_name}.txt")

print("=" * 60)
print(f"TXT路径: {txt_path}")
print(f"文件存在: {os.path.exists(txt_path)}")
print(f"文件夹存在: {os.path.exists(folder_path)}")

if os.path.exists(folder_path):
    print(f"文件夹内容: {os.listdir(folder_path)}")

if os.path.exists(txt_path):
    with open(txt_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    print(f"\n文件内容长度: {len(content)}")
    print(f"文件内容前500字符:\n{content[:500]}")
    
    try:
        ocr_list = ast.literal_eval(content)
        print(f"\n解析成功，列表长度: {len(ocr_list)}")
        print(f"\n前10个元素:")
        for i, item in enumerate(ocr_list[:10]):
            print(f"  索引{i}: '{item}'")
    except Exception as e:
        print(f"解析失败: {e}")
else:
    print("文件不存在!")
print("=" * 60)
