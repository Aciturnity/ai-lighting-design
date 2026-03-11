# -*- coding: utf-8 -*-
"""
同步更新 products_summary.json 文件
从已修复的 light_products JSON 文件中读取正确的品牌和型号信息
"""
import os
import json
import logging
from datetime import datetime
from typing import Dict, Any, List

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('sync_products_summary.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIGHT_PRODUCTS_DIR = os.path.join(BASE_DIR, 'light_products')
PRODUCTS_EXPORT_DIR = os.path.join(BASE_DIR, 'products_export')
PRODUCTS_SUMMARY_PATH = os.path.join(PRODUCTS_EXPORT_DIR, 'products_summary.json')


def load_light_product(file_id: str) -> Dict[str, Any]:
    """从light_products目录加载单个产品JSON文件"""
    json_path = os.path.join(LIGHT_PRODUCTS_DIR, f"{file_id}.json")
    if not os.path.exists(json_path):
        return None
    
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logging.error(f"加载文件失败 {json_path}: {e}")
        return None


def sync_products_summary():
    """同步更新products_summary.json文件"""
    logging.info("=" * 60)
    logging.info("开始同步更新 products_summary.json")
    logging.info("=" * 60)
    
    if not os.path.exists(PRODUCTS_SUMMARY_PATH):
        logging.error(f"products_summary.json 文件不存在: {PRODUCTS_SUMMARY_PATH}")
        return
    
    with open(PRODUCTS_SUMMARY_PATH, 'r', encoding='utf-8') as f:
        summary_data = json.load(f)
    
    products_list = summary_data.get("产品列表", [])
    total_products = len(products_list)
    logging.info(f"产品总数: {total_products}")
    
    updated_count = 0
    error_count = 0
    
    for i, product in enumerate(products_list):
        file_id = product.get("文件夹名称", "")
        if not file_id:
            continue
        
        if (i + 1) % 500 == 0:
            logging.info(f"处理进度: {i+1}/{total_products}")
        
        light_product = load_light_product(file_id)
        if not light_product:
            continue
        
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
            logging.info(f"  [{file_id}] 修复型号: '{current_model}' -> '{correct_model}'")
            needs_update = True
        
        if correct_brand and correct_brand != current_brand:
            product["品牌"] = correct_brand
            logging.info(f"  [{file_id}] 修复品牌: '{current_brand}' -> '{correct_brand}'")
            needs_update = True
        
        if correct_number and correct_number != current_number:
            product["产品编号"] = correct_number
            logging.info(f"  [{file_id}] 修复编号: '{current_number}' -> '{correct_number}'")
            needs_update = True
        
        if needs_update:
            updated_count += 1
    
    summary_data["导出时间"] = datetime.now().isoformat()
    summary_data["同步说明"] = "从light_products修复后的数据同步更新"
    
    backup_path = PRODUCTS_SUMMARY_PATH + ".backup"
    if not os.path.exists(backup_path):
        import shutil
        shutil.copy(PRODUCTS_SUMMARY_PATH, backup_path)
        logging.info(f"已创建备份文件: {backup_path}")
    
    with open(PRODUCTS_SUMMARY_PATH, 'w', encoding='utf-8') as f:
        json.dump(summary_data, f, ensure_ascii=False, indent=4)
    
    logging.info("=" * 60)
    logging.info("同步完成!")
    logging.info(f"总产品数: {total_products}")
    logging.info(f"已更新: {updated_count}")
    logging.info(f"处理失败: {error_count}")
    logging.info("=" * 60)
    
    return updated_count


if __name__ == "__main__":
    print("=" * 60)
    print("开始执行同步脚本...")
    print(f"BASE_DIR: {BASE_DIR}")
    print(f"LIGHT_PRODUCTS_DIR: {LIGHT_PRODUCTS_DIR}")
    print(f"PRODUCTS_SUMMARY_PATH: {PRODUCTS_SUMMARY_PATH}")
    print(f"LIGHT_PRODUCTS_DIR exists: {os.path.exists(LIGHT_PRODUCTS_DIR)}")
    print(f"PRODUCTS_SUMMARY_PATH exists: {os.path.exists(PRODUCTS_SUMMARY_PATH)}")
    print("=" * 60)
    
    result = sync_products_summary()
    print(f"\n同步完成，更新了 {result} 条记录")
