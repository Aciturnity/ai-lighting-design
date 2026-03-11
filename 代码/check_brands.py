# -*- coding: utf-8 -*-
import os
import json

BASE_DIR = r"c:\Users\lml\Desktop\项目汇总\AI内容生成平台\ai_note_generate-master (1)\ai_note_generate-master"
PRODUCTS_SUMMARY_PATH = os.path.join(BASE_DIR, "frontend", "public", "data", "products_summary.json")

with open(PRODUCTS_SUMMARY_PATH, 'r', encoding='utf-8') as f:
    data = json.load(f)

products = data.get("产品列表", [])
print(f"总产品数: {len(products)}")

brands = set()
for p in products:
    brand = p.get("品牌", "")
    if brand:
        brands.add(brand)

print(f"品牌列表: {sorted(brands)}")
print(f"品牌数量: {len(brands)}")
