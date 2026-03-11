# -*- coding: utf-8 -*-
"""
修复产品数据：
1. 删除产品ID 161, 864, 1261, 2011, 2852
2. 产品ID 57的品牌从"EM"改成"ANOLIS"
3. 统一品牌名称：ACALIGHTING和ACA LIGHTING都改成ACA LIGHTING
"""
import os
import json

BASE_DIR = r"c:\Users\lml\Desktop\项目汇总\AI内容生成平台\ai_note_generate-master (1)\ai_note_generate-master"
PRODUCTS_SUMMARY_PATH = os.path.join(BASE_DIR, "frontend", "public", "data", "products_summary.json")
PRODUCTS_EXPORT_PATH = os.path.join(BASE_DIR, "products_export", "products_summary.json")
LIGHT_PRODUCTS_DIR = os.path.join(BASE_DIR, "light_products")

DELETE_IDS = [161, 864, 1261, 2011, 2852]
BRAND_FIXES = {
    "EM": "ANOLIS",
    "ACALIGHTING": "ACA LIGHTING",
    "AIRAM": "ACA LIGHTING"
}

print("=" * 60)
print("修复产品数据")
print("=" * 60)

with open(PRODUCTS_SUMMARY_PATH, 'r', encoding='utf-8') as f:
    data = json.load(f)

products = data.get("产品列表", [])
original_count = len(products)
print(f"原始产品数: {original_count}")

deleted_count = 0
brand_fixed_count = 0

new_products = []
for p in products:
    product_id = p.get("产品ID", 0)
    
    if product_id in DELETE_IDS:
        print(f"删除产品ID {product_id}: {p.get('产品型号', '')}")
        deleted_count += 1
        
        folder_name = p.get("文件夹名称", "")
        if folder_name:
            json_path = os.path.join(LIGHT_PRODUCTS_DIR, f"{folder_name}.json")
            if os.path.exists(json_path):
                os.remove(json_path)
                print(f"  删除文件: {json_path}")
        
        continue
    
    brand = p.get("品牌", "")
    if brand in BRAND_FIXES:
        new_brand = BRAND_FIXES[brand]
        print(f"产品ID {product_id}: 品牌 '{brand}' -> '{new_brand}'")
        p["品牌"] = new_brand
        brand_fixed_count += 1
        
        folder_name = p.get("文件夹名称", "")
        if folder_name:
            json_path = os.path.join(LIGHT_PRODUCTS_DIR, f"{folder_name}.json")
            if os.path.exists(json_path):
                with open(json_path, 'r', encoding='utf-8') as f:
                    lp_data = json.load(f)
                if "产品基础信息" in lp_data:
                    lp_data["产品基础信息"]["品牌"] = new_brand
                    with open(json_path, 'w', encoding='utf-8') as f:
                        json.dump(lp_data, f, ensure_ascii=False, indent=4)
                    print(f"  更新文件: {json_path}")
    
    new_products.append(p)

product_id_map = {}
for i, p in enumerate(new_products):
    old_id = p.get("产品ID", 0)
    product_id_map[old_id] = i + 1
    p["产品ID"] = i + 1

data["产品列表"] = new_products
data["总产品数"] = len(new_products)

with open(PRODUCTS_SUMMARY_PATH, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=4)
print(f"\n已更新: {PRODUCTS_SUMMARY_PATH}")

with open(PRODUCTS_EXPORT_PATH, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=4)
print(f"已更新: {PRODUCTS_EXPORT_PATH}")

print("\n" + "=" * 60)
print("修复完成!")
print(f"删除产品: {deleted_count} 个")
print(f"品牌修正: {brand_fixed_count} 个")
print(f"最终产品数: {len(new_products)}")
print("=" * 60)
