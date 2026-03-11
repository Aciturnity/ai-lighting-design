# -*- coding: utf-8 -*-
import os
import json

BASE_DIR = r"c:\Users\lml\Desktop\项目汇总\AI内容生成平台\ai_note_generate-master (1)\ai_note_generate-master"
PRODUCTS_SUMMARY_PATH = os.path.join(BASE_DIR, "frontend", "public", "data", "products_summary.json")
PRODUCTS_EXPORT_PATH = os.path.join(BASE_DIR, "products_export", "products_summary.json")
LIGHT_PRODUCTS_DIR = os.path.join(BASE_DIR, "light_products")

print("=" * 60)
print("批量修改品牌名称")
print("=" * 60)

with open(PRODUCTS_SUMMARY_PATH, 'r', encoding='utf-8') as f:
    content = f.read()

original_anolis_count = content.count('"品牌": "ANOLIS"')
original_acalighting_count = content.count('"品牌": "ACALIGHTING"')

print(f"ANOLIS 数量: {original_anolis_count}")
print(f"ACALIGHTING 数量: {original_acalighting_count}")

content = content.replace('"品牌": "ANOLIS"', '"品牌": "Anolis"')
content = content.replace('"品牌": "ACALIGHTING"', '"品牌": "ACA LIGHTING"')

with open(PRODUCTS_SUMMARY_PATH, 'w', encoding='utf-8') as f:
    f.write(content)

with open(PRODUCTS_EXPORT_PATH, 'w', encoding='utf-8') as f:
    f.write(content)

print(f"\n已更新: {PRODUCTS_SUMMARY_PATH}")
print(f"已更新: {PRODUCTS_EXPORT_PATH}")

data = json.loads(content)
products = data.get("产品列表", [])

for p in products:
    brand = p.get("品牌", "")
    folder_name = p.get("文件夹名称", "")
    
    if brand in ["ANOLIS", "ACALIGHTING"]:
        json_path = os.path.join(LIGHT_PRODUCTS_DIR, f"{folder_name}.json")
        if os.path.exists(json_path):
            with open(json_path, 'r', encoding='utf-8') as f:
                lp_content = f.read()
            
            new_brand = "Anolis" if brand == "ANOLIS" else "ACA LIGHTING"
            lp_content = lp_content.replace('"品牌": "ANOLIS"', f'"品牌": "{new_brand}"')
            lp_content = lp_content.replace('"品牌": "ACALIGHTING"', f'"品牌": "{new_brand}"')
            
            with open(json_path, 'w', encoding='utf-8') as f:
                f.write(lp_content)
            print(f"更新文件: {folder_name}.json")

print("\n" + "=" * 60)
print("修改完成!")
print("=" * 60)
