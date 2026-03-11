# -*- coding: utf-8 -*-
import os
import re
import ast

BASE_DIR = r"c:\Users\lml\Desktop\项目汇总\AI内容生成平台\ai_note_generate-master (1)\ai_note_generate-master"
PADDLEOCR_OUTPUT_DIR = os.path.join(BASE_DIR, "paddleOCR_output")

file_id = "1hrnFTPQSChrH1LpAbofg"
folder_path = os.path.join(PADDLEOCR_OUTPUT_DIR, f"-{file_id}")
txt_path = os.path.join(folder_path, f"-{file_id}.txt")

print(f"TXT路径: {txt_path}")
print(f"文件存在: {os.path.exists(txt_path)}")

with open(txt_path, 'r', encoding='utf-8') as f:
    content = f.read()

ocr_list = ast.literal_eval(content)
print(f"列表长度: {len(ocr_list)}")

print("\n所有元素:")
for i, item in enumerate(ocr_list):
    print(f"索引 {i}: {repr(item)}")

print("\n包含光通量或lm的元素:")
for i, item in enumerate(ocr_list):
    if '光通量' in str(item) or 'lm' in str(item).lower():
        print(f"索引 {i}: {repr(item)}")
