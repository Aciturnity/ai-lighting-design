# -*- coding: utf-8 -*-
"""
同步更新 products_summary.json 文件 - 简化版
直接从已修复的 light_products JSON 文件同步正确的品牌和型号信息
"""
import os
import json
import shutil
from datetime import datetime

BASE_DIR = r"c:\Users\lml\Desktop\项目汇总\AI内容生成平台\ai_note_generate-master (1)\ai_note_generate-master"
LIGHT_PRODUCTS_DIR = os.path.join(BASE_DIR, "light_products")
PRODUCTS_SUMMARY_PATH = os.path.join(BASE_DIR, "products_export", "products_summary.json")

print("=" * 60)
print("开始同步更新 products_summary.json")
print("=" * 60)
print(f"BASE_DIR: {BASE_DIR}")
print(f"LIGHT_PRODUCTS_DIR: {LIGHT_PRODUCTS_DIR}")
print(f"PRODUCTS_SUMMARY_PATH: {PRODUCTS_SUMMARY_PATH}")
print(f"LIGHT_PRODUCTS_DIR exists: {os.path.exists(LIGHT_PRODUCTS_DIR)}")
print(f"PRODUCTS_SUMMARY_PATH exists: {os.path.exists(PRODUCTS_SUMMARY_PATH)}")

if not os.path.exists(PRODUCTS_SUMMARY_PATH):
    print("错误: products_summary.json 文件不存在!")
    exit(1)

with open(PRODUCTS_SUMMARY_PATH, 'r', encoding='utf-8') as f:
    summary_data = json.load(f)

products_list = summary_data.get("产品列表", [])
total_products = len(products_list)
print(f"产品总数: {total_products}")

backup_path = PRODUCTS_SUMMARY_PATH + ".backup"
if not os.path.exists(backup_path):
    shutil.copy(PRODUCTS_SUMMARY_PATH, backup_path)
    print(f"已创建备份文件: {backup_path}")

updated_count = 0
not_found_count = 0

for i, product in enumerate(products_list):
    file_id = product.get("文件夹名称", "")
    if not file_id:
        continue
    
    if (i + 1) % 500 == 0:
        print(f"处理进度: {i+1}/{total_products}")
    
    json_path = os.path.join(LIGHT_PRODUCTS_DIR, f"{file_id}.json")
    
    if not os.path.exists(json_path):
        not_found_count += 1
        continue
    
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            light_product = json.load(f)
        
        basic_info = light_product.get("产品基础信息", {})
        
        correct_model = basic_info.get("产品型号", "")
        correct_brand = basic_info.get("品牌", "")
        correct_number = basic_info.get("产品编号", "")
        
        current_model = product.get("产品型号", "")
        current_brand = product.get("品牌", "")
        current_number = product.get("产品编号", "")
        
        needs_update = False
        
        if correct_model and correct_model != current_model:
            product["产品型号"] = correct_model
            print(f"  [{file_id}] 修复型号: '{current_model}' -> '{correct_model}'")
            needs_update = True
        
        if correct_brand and correct_brand != current_brand:
            product["品牌"] = correct_brand
            print(f"  [{file_id}] 修复品牌: '{current_brand}' -> '{correct_brand}'")
            needs_update = True
        
        if correct_number and correct_number != current_number:
            product["产品编号"] = correct_number
            print(f"  [{file_id}] 修复编号: '{current_number}' -> '{correct_number}'")
            needs_update = True
        
        if needs_update:
            updated_count += 1
            
    except Exception as e:
        print(f"处理失败 {file_id}: {e}")

summary_data["导出时间"] = datetime.now().isoformat()
summary_data["同步说明"] = "从light_products修复后的数据同步更新"

with open(PRODUCTS_SUMMARY_PATH, 'w', encoding='utf-8') as f:
    json.dump(summary_data, f, ensure_ascii=False, indent=4)

print("\n" + "=" * 60)
print("同步完成!")
print(f"总产品数: {total_products}")
print(f"已更新: {updated_count}")
print(f"未找到文件: {not_found_count}")
print("=" * 60)
